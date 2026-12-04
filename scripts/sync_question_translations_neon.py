"""Upload approved local Vietnamese question templates to Neon.

Run from the project root: python -m scripts.sync_question_translations_neon
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from services.question_bank import load_local_questions

ROOT = Path(__file__).resolve().parent.parent
TRANSLATIONS = ROOT / 'storage' / 'curated_question_bank' / 'translations.vi.json'
LANGUAGE = 'vi'
TOKENS = ('[STORYTELLER]', '[PLAYER]')


def read_translations(questions: list[dict], path: Path = TRANSLATIONS) -> dict[str, str]:
    """Load approved templates, ensuring IDs and player roles match the bank."""
    data = json.loads(path.read_text(encoding='utf-8'))
    question_by_id = {question['id']: question for question in questions}
    if not isinstance(data, dict) or not data or len(question_by_id) != len(questions):
        raise ValueError('Invalid question bank or translation file')
    if not set(data).issubset(question_by_id):
        raise ValueError('A translation refers to an unknown question')
    for question_id, template in data.items():
        if not isinstance(template, str) or not template.strip():
            raise ValueError('A Vietnamese template is empty or invalid')
        original = question_by_id[question_id].get('display_template') or question_by_id[question_id]['text']
        if any((token in template) != (token in original) for token in TOKENS):
            raise ValueError('A Vietnamese template has incorrect player placeholders')
    return data


def sync_translations(connection, questions: list[dict], translations: dict[str, str]) -> int:
    """Upsert and verify approved translations in a single transaction."""
    by_id = {q['id']: q for q in questions}
    if not translations or not set(translations).issubset(by_id):
        raise ValueError('Invalid translation IDs')
    with connection.transaction():
        rows = connection.execute(
            'SELECT question_id, question_text, display_template FROM question_bank WHERE question_id = ANY(%s)',
            (list(translations),),
        ).fetchall()
        remote = {question_id: (text, template) for question_id, text, template in rows}
        expected = {qid: (by_id[qid]['text'], by_id[qid].get('display_template')) for qid in translations}
        if remote != expected:
            raise ValueError('Neon question bank differs from local source; synchronize bank first')
        connection.execute('''CREATE TABLE IF NOT EXISTS question_translations (
            question_id TEXT NOT NULL REFERENCES question_bank(question_id),
            language TEXT NOT NULL,
            display_template TEXT NOT NULL,
            PRIMARY KEY (question_id, language)
        )''')
        with connection.cursor() as cursor:
            cursor.executemany('''INSERT INTO question_translations (question_id, language, display_template)
                VALUES (%s, %s, %s)
                ON CONFLICT (question_id, language) DO UPDATE
                SET display_template = EXCLUDED.display_template''',
                [(qid, LANGUAGE, text) for qid, text in translations.items()])
            cursor.execute('''SELECT question_id, display_template FROM question_translations
                WHERE language = %s AND question_id = ANY(%s)''', (LANGUAGE, list(translations)))
            if dict(cursor.fetchall()) != translations:
                raise ValueError('Translation verification failed')
    return len(translations)


def main() -> None:
    load_dotenv(ROOT / '.env')
    url = os.getenv('QUESTION_DB_NEO_URL')
    if not url:
        raise SystemExit('Configure QUESTION_DB_NEO_URL before syncing translations.')
    try:
        questions = load_local_questions()
        translations = read_translations(questions)
        with psycopg.connect(url, connect_timeout=10) as connection:
            count = sync_translations(connection, questions, translations)
        print(f'Uploaded and verified {count} Vietnamese question translations.')
    except Exception as exc:
        # Provider and connection exceptions can include the connection URL.
        raise SystemExit(f'Translation sync failed ({type(exc).__name__}); no partial upload was committed.') from None


if __name__ == '__main__':
    main()
