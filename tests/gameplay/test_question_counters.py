import sqlite3
import tempfile
import unittest
from pathlib import Path

from storage.question_events import QuestionEvents


class QuestionCounterTests(unittest.TestCase):
    def test_initialization_counts_existing_events_and_zero_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'stats.sqlite3'
            with sqlite3.connect(path) as db:
                db.execute('CREATE TABLE question_events (event_id TEXT PRIMARY KEY, question_id TEXT NOT NULL, action TEXT NOT NULL, occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
                db.execute("INSERT INTO question_events (event_id, question_id, action) VALUES ('old', 'a', 'skipped')")
            store = QuestionEvents('development', path)
            store.initialize((('a', 'Original A?'), ('b', 'Original B?')))
            store.record({'id': 'save', 'question_id': 'a', 'action': 'saved'})
            store.record({'id': 'save', 'question_id': 'a', 'action': 'saved'})
            store.initialize((('a', 'Original A?'), ('b', 'Original B?'), ('c', 'Original C?')))
            with sqlite3.connect(path) as db:
                counts = db.execute('SELECT question_id, shown_count, skipped_count, saved_count FROM question_counters ORDER BY question_id').fetchall()
            self.assertEqual(counts, [('a', 0, 1, 1), ('b', 0, 0, 0), ('c', 0, 0, 0)])

    def test_existing_catalog_is_migrated_and_keeps_events(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'stats.sqlite3'
            with sqlite3.connect(path) as db:
                db.execute('CREATE TABLE question_catalog (question_id TEXT PRIMARY KEY)')
                db.execute('CREATE TABLE question_events (event_id TEXT PRIMARY KEY, question_id TEXT NOT NULL, action TEXT NOT NULL, occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
                db.execute("INSERT INTO question_catalog VALUES ('q1')")
                db.execute("INSERT INTO question_events (event_id, question_id, action) VALUES ('event', 'q1', 'shown')")
                db.execute('CREATE VIEW question_counters AS SELECT question_id FROM question_catalog')
            store = QuestionEvents('development', path)
            store.initialize((('q1', 'Original question?'),))
            store.initialize((('q1', 'Updated original question?'),))
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute('SELECT question_text, shown_count FROM question_counters WHERE question_id = ?', ('q1',)).fetchone(), ('Updated original question?', 1))

    def test_original_bank_text_is_used_instead_of_display_template(self):
        from unittest.mock import patch
        question = {'id': 'q1', 'text': 'What do I like?', 'display_template': 'What does [STORYTELLER] like?'}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'stats.sqlite3'
            with patch('storage.question_events.load_questions', return_value=[question]):
                QuestionEvents('development', path).initialize()
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute('SELECT question_text FROM question_counters').fetchone(), ('What do I like?',))

    def test_all_current_bank_questions_have_counters(self):
        from services.question_bank import load_questions
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'stats.sqlite3'
            QuestionEvents('development', path).initialize()
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM question_counters').fetchone()[0], len(load_questions()))


if __name__ == '__main__':
    unittest.main()
