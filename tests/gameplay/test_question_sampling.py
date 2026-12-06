import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from services.question_bank import eligible_questions, load_questions, order_themes_by_distribution, sample_question
from storage.question_events import QuestionEvents


class QuestionSamplingTests(unittest.TestCase):
    def setUp(self):
        self.questions = [
            {'id': 'a', 'level': 'deep', 'themes': ['work', 'goals']},
            {'id': 'b', 'level': 'deep', 'themes': ['work']},
            {'id': 'c', 'level': 'shallow', 'themes': ['work']},
            {'id': 'd', 'level': 'deep', 'themes': ['travel']},
        ]

    def test_theme_level_and_personal_history(self):
        self.assertEqual(['b'], [q['id'] for q in eligible_questions(self.questions, 'Work 💼', 'deep', ['a'], [])])
        self.assertEqual({'a', 'b'}, {q['id'] for q in eligible_questions(self.questions, 'Work 💼', 'deep', [], [])})
        self.assertIsNone(sample_question(self.questions, 'Work 💼', 'deep', ['a'], ['b']))

    def test_random_and_confirmed_exclusion(self):
        self.assertEqual({'b', 'd'}, {q['id'] for q in eligible_questions(self.questions, 'Random 🎲', 'deep', [], ['a'])})

    def test_opinion_samples_only_matching_deep_questions(self):
        questions = [{'id': 'o', 'level': 'deep', 'themes': ['opinion']},
                     {'id': 'other', 'level': 'deep', 'themes': ['work']},
                     {'id': 'shallow', 'level': 'shallow', 'themes': ['opinion']}]
        self.assertEqual([questions[0]], eligible_questions(questions, 'Opinion 💭', 'deep', [], []))

    def test_theme_order_counts_only_selected_level(self):
        questions = [{'level': 'shallow', 'themes': ['work']}] * 3 + [
            {'level': 'deep', 'themes': ['opinion']},
            {'level': 'deep', 'themes': ['opinion', 'work']},
        ]
        themes = ['Work 💼', 'Opinion 💭', 'Random 🎲']
        self.assertEqual(order_themes_by_distribution(themes, questions, 'deep'),
                         ['Random 🎲', 'Opinion 💭', 'Work 💼'])
        self.assertEqual(order_themes_by_distribution(themes, questions, 'shallow'),
                         ['Random 🎲', 'Work 💼', 'Opinion 💭'])

    def test_bank_is_readable(self):
        questions = load_questions()
        self.assertTrue(questions)
        self.assertEqual(len(questions), len({q['id'] for q in questions}))

    def test_events_are_persistent_and_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'events.sqlite3'
            event = {'id': 'event-1', 'question_id': 'a', 'action': 'saved'}
            QuestionEvents('development', path).record(event)
            QuestionEvents('development', path).record(event)
            with sqlite3.connect(path) as db:
                self.assertEqual([(1,)], db.execute('select count(*) from question_events').fetchall())

    def test_production_requires_neon_url(self):
        with patch.dict('os.environ', {'QUESTION_STATS_DATABASE_URL': '', 'QUESTION_DB_NEO_URL': ''}):
            with self.assertRaises(ValueError):
                QuestionEvents('production')


if __name__ == '__main__':
    unittest.main()
