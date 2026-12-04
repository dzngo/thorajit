import unittest
from unittest.mock import patch

from scripts.sync_question_bank_neon import _bank_rows
from storage.question_events import QuestionEvents


class NeonBankSyncTests(unittest.TestCase):
    def test_keeps_original_text_and_template_separate(self):
        question = {'id': 'q', 'text': 'What do I like?', 'display_template': 'What does [STORYTELLER] like?',
                    'level': 'shallow', 'themes': ['yourself'], 'approved_at': '2026-11-01T10:00:00+00:00'}
        row = _bank_rows([question])[0]
        self.assertEqual(row[:3], ('q', 'What do I like?', 'What does [STORYTELLER] like?'))
        with self.assertRaises(ValueError):
            _bank_rows([question, question])

    @patch.dict('os.environ', {'QUESTION_DB_NEO_URL': 'postgresql://example', 'QUESTION_STATS_DATABASE_URL': ''})
    def test_stats_use_user_neon_variable(self):
        self.assertEqual(QuestionEvents(environment='production').url, 'postgresql://example')


if __name__ == '__main__':
    unittest.main()
