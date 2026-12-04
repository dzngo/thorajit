"""Upload the curated bank and initialize counters in the configured Neon database.

Run from the project root: python -m scripts.sync_question_bank_neon
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.types.json import Jsonb

from services.question_bank import load_local_questions
from storage.question_events import QuestionEvents


def _bank_rows(questions: list[dict]) -> list[tuple]:
    ids = [question['id'] for question in questions]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError('Question bank must contain unique question IDs')
    rows = []
    for question in questions:
        if not all(isinstance(question.get(key), str) and question[key].strip() for key in ('id', 'text', 'level', 'approved_at')):
            raise ValueError('A bank question is missing required fields')
        themes = question.get('themes')
        if not isinstance(themes, list) or not all(isinstance(theme, str) for theme in themes):
            raise ValueError('A bank question has invalid themes')
        template = question.get('display_template')
        if template is not None and not isinstance(template, str):
            raise ValueError('A bank question has an invalid display template')
        rows.append((question['id'], question['text'], template, question['level'], themes,
                     datetime.fromisoformat(question['approved_at'])))
    return rows


def sync_bank(connection, questions: list[dict]) -> int:
    """Upsert and verify bank rows and original counter text in one transaction."""
    rows = _bank_rows(questions)
    with connection.transaction():
        connection.execute('''CREATE TABLE IF NOT EXISTS question_bank (
            question_id TEXT PRIMARY KEY,
            question_text TEXT NOT NULL,
            display_template TEXT,
            level TEXT NOT NULL,
            themes JSONB NOT NULL,
            approved_at TIMESTAMPTZ NOT NULL
        )''')
        with connection.cursor() as cursor:
            cursor.executemany('''INSERT INTO question_bank
                (question_id, question_text, display_template, level, themes, approved_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (question_id) DO UPDATE SET
                    question_text = EXCLUDED.question_text,
                    display_template = EXCLUDED.display_template,
                    level = EXCLUDED.level,
                    themes = EXCLUDED.themes,
                    approved_at = EXCLUDED.approved_at''',
                [(qid, text, template, level, Jsonb(themes), approved_at)
                 for qid, text, template, level, themes, approved_at in rows])
            QuestionEvents(environment='production')._create_schema(connection)
            cursor.executemany('''INSERT INTO question_catalog (question_id, question_text) VALUES (%s, %s)
                ON CONFLICT (question_id) DO UPDATE SET question_text = EXCLUDED.question_text''',
                [(qid, text) for qid, text, *_ in rows])
            ids = [row[0] for row in rows]
            cursor.execute('''SELECT question_id, question_text, display_template, level, themes, approved_at
                FROM question_bank WHERE question_id = ANY(%s)''', (ids,))
            actual = {row[0]: tuple(row) for row in cursor.fetchall()}
            if actual != {row[0]: row for row in rows}:
                raise ValueError('Uploaded question bank verification failed; transaction rolled back')
            cursor.execute('SELECT question_id, question_text FROM question_counters WHERE question_id = ANY(%s)', (ids,))
            if dict(cursor.fetchall()) != {row[0]: row[1] for row in rows}:
                raise ValueError('Question counters verification failed; transaction rolled back')
    return len(rows)


def main() -> None:
    load_dotenv(Path(__file__).resolve().parent.parent / '.env')
    url = os.getenv('QUESTION_DB_NEO_URL') or os.getenv('QUESTION_STATS_DATABASE_URL')
    if not url:
        raise SystemExit('Configure QUESTION_DB_NEO_URL before syncing the question bank.')
    try:
        with psycopg.connect(url, connect_timeout=10) as connection:
            count = sync_bank(connection, load_local_questions())
        print(f'Uploaded and verified {count} questions and their counter records.')
    except Exception as exc:
        # Connection errors can include sensitive connection details; never print them.
        raise SystemExit(f'Question bank sync failed ({type(exc).__name__}). No partial upload was committed.') from None


if __name__ == '__main__':
    main()
