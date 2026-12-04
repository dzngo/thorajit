import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock, patch

from services.question_bank import load_questions
from storage.question_events import QuestionEvents
from ui.game_flow import GameFlow


class DatabaseLatencyPathTests(unittest.TestCase):
    @patch.dict('os.environ', {'WGY_ENV': 'production', 'QUESTION_DB_NEO_URL': 'postgresql://latency-test'}, clear=True)
    @patch('psycopg.connect')
    def test_repeated_bank_reads_fetch_latest_data(self, connect):
        connection = connect.return_value.__enter__.return_value
        connection.execute.return_value.fetchall.side_effect = lambda: [
            {'id': 'q', 'text': 'Original?', 'display_template': 'Original?', 'level': 'deep',
             'themes': ['friends'], 'approved_at': datetime(2026, 1, 1, tzinfo=timezone.utc)}]
        self.assertEqual(load_questions()[0]['text'], 'Original?')
        connection.execute.return_value.fetchall.side_effect = lambda: [
            {'id': 'q', 'text': 'Updated?', 'display_template': 'Updated?', 'level': 'deep',
             'themes': ['friends'], 'approved_at': datetime(2026, 1, 1, tzinfo=timezone.utc)}]
        self.assertEqual(load_questions()[0]['text'], 'Updated?')
        self.assertEqual(connect.call_count, 2)

    def test_batch_is_atomic_and_retries_do_not_double_count(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'stats.sqlite3'
            store = QuestionEvents('development', path)
            store.initialize((('q', 'Question?'),))
            events = [{'id': 'one', 'question_id': 'q', 'action': 'shown'},
                      {'id': 'two', 'question_id': 'q', 'action': 'skipped'}]
            with patch.object(store, '_connection', wraps=store._connection) as connection:
                store.record_many(events)
                self.assertEqual(connection.call_count, 1)
            store.record_many(events)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute('SELECT shown_count, skipped_count FROM question_counters').fetchone(), (1, 1))
            with self.assertRaises(KeyError):
                store.record_many([{'id': 'three', 'question_id': 'q', 'action': 'saved'}, {'id': 'bad'}])
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM question_events').fetchone()[0], 2)

    @patch('ui.game_flow.st')
    @patch('ui.game_flow.QuestionEvents')
    def test_failed_batch_remains_queued(self, events, _st):
        events.return_value.record_many.side_effect = RuntimeError('unavailable')
        flow = GameFlow(Mock(), Mock(), Mock())
        pending = [{'id': '1', 'question_id': 'q', 'action': 'shown'}]
        state = {'question_events_pending': pending.copy()}
        flow._flush_events(Mock(), state)
        self.assertEqual(state['question_events_pending'], pending)
        flow.game_service.set_state.assert_not_called()


if __name__ == '__main__':
    unittest.main()
