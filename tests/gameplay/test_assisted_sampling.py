import sqlite3
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from services.assisted_sampling import DIMENSIONS, assisted_candidates, retrieve_similar
from ui.game_flow import GameFlow


class AssistedSamplingTests(unittest.TestCase):
    def setUp(self):
        self.questions = [{'id': f'q{i}', 'text': f'Question {i}?', 'level': 'deep', 'themes': ['friends']} for i in range(20)]
        self.questions.append({'id': 'excluded', 'text': 'Other theme?', 'level': 'deep', 'themes': ['work']})
        self.room = SimpleNamespace(players=[SimpleNamespace(player_id='p', name='P'), SimpleNamespace(player_id='l', name='L')], settings=SimpleNamespace(language='en'))
        self.state = {'storyteller_order': ['p'], 'turn_index': 0, 'selected_theme': 'Friends 🤝', 'selected_level': 'deep',
                      'question': {'question_id': 'q0', 'question': 'Question 0?', 'source': 'bank'},
                      'question_seen_by_player': {'p': ['q0']}}
        self.flow = GameFlow(Mock(), Mock(), Mock())
        self.flow._save_state = Mock()

    @patch('ui.game_flow.st')
    @patch('ui.game_flow.load_questions')
    @patch('ui.game_flow.assisted_candidates', side_effect=RuntimeError('unavailable'))
    @patch('services.question_bank.random.choice', side_effect=lambda items: items[0])
    def test_failed_assist_is_not_retried_on_every_next_click(self, _choice, assisted, load, _st):
        load.return_value = self.questions
        self.state['consecutive_question_skips'] = 4
        for _ in range(4):
            self.assertTrue(self.flow._prepare_question(self.room, self.state, 'prefill', notify=True, force=True))
        self.assertEqual(assisted.call_count, 1)

    @patch('ui.game_flow.st')
    @patch('ui.game_flow.load_questions')
    @patch('ui.game_flow.assisted_candidates')
    @patch('services.question_bank.random.choice', side_effect=lambda items: items[0])
    def test_trigger_batches_in_order_and_regenerates(self, _choice, assisted, load, _st):
        load.return_value = self.questions
        assisted.side_effect = [['q9', 'q8', 'q7', 'q6', 'q5'], ['q19', 'q18', 'q17']]
        for _ in range(4):
            self.assertTrue(self.flow._prepare_question(self.room, self.state, 'prefill', notify=True, force=True))
        assisted.assert_not_called()
        self.assertTrue(self.flow._prepare_question(self.room, self.state, 'prefill', notify=True, force=True))
        self.assertEqual(self.state['question']['question_id'], 'q9')
        self.assertEqual(assisted.call_count, 1)
        history = assisted.call_args.args[2]
        self.assertEqual(len(history), 5)
        self.assertTrue(all(item['action'] == 'skipped' for item in history))
        self.assertNotIn('excluded', [item['id'] for item in assisted.call_args.args[3]])
        for expected in ['q10', 'q8', 'q11', 'q7', 'q12', 'q6', 'q13', 'q5', 'q14']:
            self.flow._prepare_question(self.room, self.state, 'prefill', notify=True, force=True)
            self.assertEqual(self.state['question']['question_id'], expected)
        self.assertEqual(assisted.call_count, 1)
        self.flow._prepare_question(self.room, self.state, 'prefill', notify=True, force=True)
        self.assertEqual(self.state['question']['question_id'], 'q19')
        self.assertEqual(assisted.call_count, 2)
        self.assertEqual(len(assisted.call_args.args[2]), 15)

    @patch('ui.game_flow.st')
    @patch('ui.game_flow.load_questions')
    @patch('ui.game_flow.assisted_candidates', return_value=['q1', 'q2'])
    @patch('services.question_bank.random.choice', side_effect=lambda items: items[0])
    def test_reserved_questions_remain_usable_when_random_pool_is_empty(self, _choice, assisted, load, _st):
        load.return_value = self.questions[:3]
        self.state['consecutive_question_skips'] = 4
        self.flow._prepare_question(self.room, self.state, 'prefill', notify=True, force=True)
        self.assertEqual(self.state['question']['question_id'], 'q1')
        self.flow._prepare_question(self.room, self.state, 'prefill', notify=True, force=True)
        self.assertEqual(self.state['question']['question_id'], 'q2')
        self.assertEqual(assisted.call_count, 1)

    @patch('ui.game_flow.st')
    @patch('ui.game_flow.load_questions')
    @patch('ui.game_flow.assisted_candidates', side_effect=RuntimeError('unavailable'))
    @patch('services.question_bank.random.choice', side_effect=lambda items: items[0])
    def test_failure_falls_back_to_eligible_random_question(self, _choice, _assisted, load, _st):
        load.return_value = self.questions
        self.state['consecutive_question_skips'] = 4
        self.flow._prepare_question(self.room, self.state, 'prefill', notify=True, force=True)
        self.assertEqual(self.state['question']['question_id'], 'q1')
        self.assertEqual(self.state['consecutive_question_skips'], 5)

    @patch('services.assisted_sampling.validate_vector_cache')
    @patch('services.assisted_sampling.retrieve_similar', return_value=['q0'])
    @patch('services.assisted_sampling.get_llm')
    def test_generated_question_is_only_a_search_query(self, get_llm, retrieve, _validate):
        get_llm.return_value.parse_structured.return_value = SimpleNamespace(question='What do I like?')
        result = assisted_candidates('Friends 🤝', 'deep', [{'action': 'skipped', 'question': 'Old question?'}], self.questions[:1])
        self.assertEqual(result, ['q0'])
        get_llm.assert_called_once_with('gemini-3.5-flash-lite-high', timeout=12.0)
        retrieve.assert_called_once_with('What do I like?', self.questions[:1])

    @patch('ui.game_flow.st')
    def test_changing_setup_resets_assisted_batch_and_skip_count(self, _st):
        self.state.update(consecutive_question_skips=7, assisted_candidate_ids=['q1'], assisted_next_source='random')
        self.flow._clear_question_draft(SimpleNamespace(room_code='TEST'), self.state)
        self.assertEqual(self.state['consecutive_question_skips'], 0)
        self.assertEqual(self.state['assisted_candidate_ids'], [])
        self.assertEqual(self.state['assisted_next_source'], 'ai')

    @patch('services.assisted_sampling.validate_vector_cache', side_effect=ValueError('missing vectors'))
    @patch('services.assisted_sampling.get_llm')
    def test_missing_vectors_fail_before_calling_model(self, get_llm, _validate):
        with self.assertRaises(ValueError):
            assisted_candidates('Friends', 'deep', [], self.questions[:1])
        get_llm.assert_not_called()

    def test_missing_vector_file_is_detected(self):
        from services.assisted_sampling import VectorCacheError, validate_vector_cache
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(VectorCacheError):
                validate_vector_cache(self.questions[:1], database=Path(directory) / 'missing.sqlite3')

    @patch('ui.game_flow.st')
    @patch('ui.game_flow.load_questions')
    @patch('ui.game_flow.assisted_candidates', side_effect=RuntimeError('unavailable'))
    @patch('services.question_bank.random.choice', side_effect=lambda items: items[0])
    def test_failed_assist_retries_after_five_more_skips(self, _choice, assisted, load, _st):
        load.return_value = self.questions
        self.state['consecutive_question_skips'] = 4
        for _ in range(6):
            self.flow._prepare_question(self.room, self.state, 'prefill', notify=True, force=True)
        self.assertEqual(assisted.call_count, 2)

    @patch('services.assisted_sampling.OpenAI')
    @patch('services.assisted_sampling._get_secret', return_value='test-key')
    def test_embedding_ranks_only_supplied_candidates(self, _secret, client):
        import hashlib
        vectors = [[1.0, 0.0] + [0.0] * (DIMENSIONS - 2), [0.0, 1.0] + [0.0] * (DIMENSIONS - 2)]
        client.return_value.embeddings.create.return_value = SimpleNamespace(data=[SimpleNamespace(embedding=vectors[1])])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'embeddings.sqlite3'
            with sqlite3.connect(path) as db:
                db.execute('CREATE TABLE embeddings (text_hash TEXT, model TEXT, dimensions INT, vector BLOB)')
                db.execute('CREATE TABLE bank_vectors (question_id TEXT, text_hash TEXT, model TEXT, dimensions INT)')
                for candidate, vector in zip(self.questions[:2], vectors):
                    digest = hashlib.sha256(candidate['text'].encode()).hexdigest()
                    db.execute('INSERT INTO bank_vectors VALUES (?, ?, ?, ?)', (candidate['id'], digest, 'text-embedding-3-small', DIMENSIONS))
                    db.execute('INSERT INTO embeddings VALUES (?, ?, ?, ?)', (digest, 'text-embedding-3-small', DIMENSIONS, struct.pack(f'<{DIMENSIONS}f', *vector)))
            self.assertEqual(retrieve_similar('query', self.questions[:2], database=path), ['q1', 'q0'])


if __name__ == '__main__':
    unittest.main()
