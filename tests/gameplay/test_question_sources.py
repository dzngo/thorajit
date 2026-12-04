import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from services.question_bank import load_questions


class QuestionSourceTests(unittest.TestCase):
    @patch.dict('os.environ', {'WGY_ENV': 'development', 'QUESTION_DB_NEO_URL': 'unused'}, clear=True)
    @patch('services.question_bank.load_local_questions', return_value=[{'id': 'local'}])
    @patch('psycopg.connect')
    def test_development_reads_local_bank(self, connect, _local):
        self.assertEqual(load_questions(), [{'id': 'local'}])
        connect.assert_not_called()

    @patch.dict('os.environ', {'WGY_ENV': 'production', 'QUESTION_DB_NEO_URL': 'postgresql://example'}, clear=True)
    @patch('services.question_bank.load_local_questions')
    @patch('psycopg.connect')
    def test_production_reads_neon(self, connect, local):
        connection = connect.return_value.__enter__.return_value
        connection.execute.return_value.fetchall.return_value = [
            {'id': 'q', 'text': 'Original?', 'display_template': '[STORYTELLER]?',
             'level': 'deep', 'themes': ['friends'], 'approved_at': datetime(2026, 1, 1, tzinfo=timezone.utc)}
        ]
        questions = load_questions()
        self.assertEqual(questions[0]['text'], 'Original?')
        self.assertEqual(questions[0]['display_template'], '[STORYTELLER]?')
        self.assertEqual(questions[0]['approved_at'], '2026-01-01T00:00:00+00:00')
        local.assert_not_called()

    @patch.dict('os.environ', {'WGY_ENV': 'production', 'QUESTION_DB_NEO_URL': 'postgresql://example'}, clear=True)
    @patch('services.question_bank.load_local_questions')
    @patch('psycopg.connect', side_effect=Exception('sensitive connection info'))
    def test_production_failure_does_not_fallback_or_expose_connection(self, _connect, local):
        with self.assertRaisesRegex(RuntimeError, '^Unable to load the production question bank from Neon\\.$'):
            load_questions()
        local.assert_not_called()


if __name__ == '__main__':
    unittest.main()
