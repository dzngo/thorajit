import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from services.question_bank import choose_listener, prepare_saved_question
from ui.game_flow import GameFlow


class PlayerPlaceholderTests(unittest.TestCase):
    def setUp(self):
        self.players = [SimpleNamespace(player_id='a', name='Alex'),
                        SimpleNamespace(player_id='b', name='Bea'),
                        SimpleNamespace(player_id='c', name='Cam')]

    def test_storyteller_never_selected(self):
        with patch('services.question_bank.random.choice', side_effect=lambda players: players[0]) as choice:
            self.assertEqual(choose_listener(self.players, 'a').name, 'Bea')
            self.assertEqual([p.player_id for p in choice.call_args.args[0]], ['b', 'c'])
        with self.assertRaises(ValueError):
            choose_listener(self.players[:1], 'a')

    def test_saved_question_keeps_text_unless_target_is_storyteller(self):
        saved = {'question': 'What do I like about Bea?', 'question_en': 'What do I like about Bea?',
                 'placeholder_player_id': 'b', 'placeholder_player_name': 'Bea'}
        self.assertEqual(prepare_saved_question(saved, self.players, 'a')['question'], saved['question'])
        with patch('services.question_bank.random.choice', side_effect=lambda players: players[0]):
            result = prepare_saved_question(saved, self.players, 'b')
        self.assertEqual(result['question'], 'What do I like about Alex?')
        self.assertEqual(result['question_en'], 'What do I like about Alex?')
        self.assertEqual(result['placeholder_player_id'], 'a')
        self.assertEqual(saved['question'], 'What do I like about Bea?')

    @patch('ui.game_flow.st')
    @patch('ui.game_flow.sample_question')
    @patch('ui.game_flow.load_questions', return_value=[])
    def test_proposed_question_resolves_all_placeholders_before_saving(self, _load, sample, st):
        sample.return_value = {'id': 'q', 'text': 'Would [PLAYER] ask [PLAYER]?', 'level': 'deep'}
        llm = Mock()
        llm.translate_text_with_trace.return_value = {'text': 'Est-ce que Bea demande à Bea ?', 'error': ''}
        flow = GameFlow(Mock(), Mock(), llm)
        flow._save_state = Mock()
        room = SimpleNamespace(players=self.players, settings=SimpleNamespace(language='fr'))
        state = {'storyteller_order': ['a'], 'turn_index': 0, 'selected_theme': 'Friends 🤝', 'selected_level': 'deep'}
        with patch('services.question_bank.random.choice', side_effect=lambda players: players[0]):
            self.assertTrue(flow._prepare_question(room, state, 'prefill', notify=False))
        self.assertEqual(state['question']['question'], 'Est-ce que Bea demande à Bea ?')
        self.assertEqual(state['question']['question_en'], 'Would Bea ask Bea?')
        self.assertEqual(state['question']['placeholder_player_id'], 'b')
        self.assertEqual(llm.translate_text_with_trace.call_args.args[0], 'Would Bea ask Bea?')
        self.assertEqual(st.session_state.__setitem__.call_args.args, ('prefill', state['question']['question']))

    def test_saved_question_updates_both_roles_without_name_swap_collision(self):
        saved = {'question': 'What does Alex like about Bea?', 'question_en': 'What does Alex like about Bea?',
                 'placeholder_storyteller_name': 'Alex', 'placeholder_player_id': 'b', 'placeholder_player_name': 'Bea'}
        with patch('services.question_bank.random.choice', side_effect=lambda players: players[0]):
            result = prepare_saved_question(saved, self.players, 'b')
        self.assertEqual(result['question'], 'What does Bea like about Alex?')
        self.assertEqual(result['question_en'], 'What does Bea like about Alex?')
        self.assertEqual(result['placeholder_storyteller_name'], 'Bea')
        self.assertEqual(result['placeholder_player_id'], 'a')

    @patch('ui.game_flow.st')
    @patch('ui.game_flow.sample_question')
    @patch('ui.game_flow.load_questions', return_value=[])
    def test_display_template_resolves_both_roles_before_translation(self, _load, sample, st):
        sample.return_value = {'id': 'q', 'text': 'What do I like about [PLAYER]?',
                               'display_template': 'What does [STORYTELLER] like about [PLAYER]?', 'level': 'deep'}
        llm = Mock()
        llm.translate_text_with_trace.return_value = {'text': 'Que pense Alex de Bea ?', 'error': ''}
        flow = GameFlow(Mock(), Mock(), llm)
        flow._save_state = Mock()
        room = SimpleNamespace(players=self.players, settings=SimpleNamespace(language='fr'))
        state = {'storyteller_order': ['a'], 'turn_index': 0, 'selected_theme': 'Friends 🤝', 'selected_level': 'deep'}
        with patch('services.question_bank.random.choice', side_effect=lambda players: players[0]):
            self.assertTrue(flow._prepare_question(room, state, 'prefill', notify=False))
        self.assertEqual(state['question']['question'], 'Que pense Alex de Bea ?')
        self.assertEqual(state['question']['question_en'], 'What does Alex like about Bea?')
        self.assertEqual(state['question']['placeholder_storyteller_name'], 'Alex')
        self.assertEqual(llm.translate_text_with_trace.call_args.args[0], 'What does Alex like about Bea?')

    @patch('ui.game_flow.st')
    @patch('ui.game_flow.sample_question')
    @patch('ui.game_flow.load_questions', return_value=[])
    def test_translation_retries_missing_name(self, _load, sample, _st):
        sample.return_value = {'id': 'q', 'text': 'What about [PLAYER]?', 'level': 'deep'}
        llm = Mock()
        llm.translate_text_with_trace.side_effect = [
            {'text': 'Et cette personne ?', 'error': ''},
            {'text': 'Et Bea ?', 'error': ''},
        ]
        flow = GameFlow(Mock(), Mock(), llm)
        flow._save_state = Mock()
        room = SimpleNamespace(players=self.players, settings=SimpleNamespace(language='fr'))
        state = {'storyteller_order': ['a'], 'turn_index': 0, 'selected_theme': 'Friends 🤝', 'selected_level': 'deep'}
        with patch('services.question_bank.random.choice', side_effect=lambda players: players[0]):
            self.assertTrue(flow._prepare_question(room, state, 'prefill', notify=False))
        self.assertEqual(state['question']['question'], 'Et Bea ?')
        self.assertFalse(state['question']['translation_fallback'])
        self.assertEqual(llm.translate_text_with_trace.call_count, 2)

    @patch('ui.game_flow.st')
    @patch('ui.game_flow.sample_question')
    @patch('ui.game_flow.load_questions', return_value=[])
    def test_translation_service_failure_falls_back_to_english(self, _load, sample, _st):
        sample.return_value = {'id': 'q', 'text': 'What about [PLAYER]?', 'level': 'deep'}
        llm = Mock()
        llm.translate_text_with_trace.return_value = {'text': '', 'error': 'service unavailable'}
        flow = GameFlow(Mock(), Mock(), llm)
        flow._save_state = Mock()
        room = SimpleNamespace(players=self.players, settings=SimpleNamespace(language='fr'))
        state = {'storyteller_order': ['a'], 'turn_index': 0, 'selected_theme': 'Friends 🤝', 'selected_level': 'deep'}
        self.assertTrue(flow._prepare_question(room, state, 'prefill', notify=False))
        self.assertTrue(state['question']['translation_fallback'])
        self.assertEqual(state['question']['question'], state['question']['question_en'])
        self.assertNotIn('[PLAYER]', state['question']['question'])

    @patch('ui.game_flow.st')
    @patch('ui.game_flow.sample_question')
    @patch('ui.game_flow.load_questions', return_value=[])
    def test_translation_losing_name_falls_back_to_english(self, _load, sample, st):
        sample.return_value = {'id': 'q', 'text': 'What about [PLAYER]?', 'level': 'deep'}
        llm = Mock()
        llm.translate_text_with_trace.return_value = {'text': 'Et cette personne ?', 'error': ''}
        flow = GameFlow(Mock(), Mock(), llm)
        flow._save_state = Mock()
        room = SimpleNamespace(players=self.players, settings=SimpleNamespace(language='fr'))
        state = {'storyteller_order': ['a'], 'turn_index': 0, 'selected_theme': 'Friends 🤝', 'selected_level': 'deep'}
        self.assertTrue(flow._prepare_question(room, state, 'prefill', notify=False))
        self.assertIn(state['question']['placeholder_player_name'], state['question']['question'])
        self.assertNotIn('[PLAYER]', state['question']['question'])
        self.assertTrue(state['question']['translation_fallback'])
        self.assertEqual(llm.translate_text_with_trace.call_count, 2)


if __name__ == '__main__':
    unittest.main()
