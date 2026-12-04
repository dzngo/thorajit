"""Upload the existing local bank embeddings to Neon without regenerating them."""
from __future__ import annotations

import hashlib
import json
import math
import os
import sqlite3
import struct
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from services.assisted_sampling import DIMENSIONS, EMBEDDING_MODEL, VECTOR_DATABASE, _validate_vector
from services.question_bank import load_local_questions


def read_vectors(questions: list[dict], database: Path = VECTOR_DATABASE) -> list[tuple]:
    ids = [question['id'] for question in questions]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError('The question bank must contain unique question IDs')
    rows = []
    with sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True) as db:
        for question in questions:
            digest = hashlib.sha256(question['text'].encode('utf-8')).hexdigest()
            row = db.execute('''SELECT e.vector FROM bank_vectors b JOIN embeddings e
                USING (text_hash, model, dimensions)
                WHERE b.question_id=? AND b.text_hash=? AND b.model=? AND b.dimensions=?''',
                (question['id'], digest, EMBEDDING_MODEL, DIMENSIONS)).fetchone()
            if not row or len(row[0]) != DIMENSIONS * 4:
                raise ValueError('A question embedding is missing or out of date')
            vector = struct.unpack(f'<{DIMENSIONS}f', row[0])
            _validate_vector(vector)
            rows.append((question['id'], digest, vector))
    return rows


def sync_embeddings(connection, questions: list[dict], vectors: list[tuple]) -> int:
    """Upload and verify all vectors atomically without overwriting bank content."""
    expected_questions = {question['id']: question['text'] for question in questions}
    if not vectors or len(vectors) != len(expected_questions) or {row[0] for row in vectors} != set(expected_questions):
        raise ValueError('Embedding IDs do not match the question bank')
    for question_id, digest, vector in vectors:
        if digest != hashlib.sha256(expected_questions[question_id].encode('utf-8')).hexdigest():
            raise ValueError('An embedding does not match the original question text')
        _validate_vector(vector)
    with connection.transaction():
        actual_questions = dict(connection.execute('SELECT question_id, question_text FROM question_bank').fetchall())
        if actual_questions != expected_questions:
            raise ValueError('Neon question bank differs from the local bank; synchronize the bank first')
        connection.execute('CREATE EXTENSION IF NOT EXISTS vector')
        connection.execute('''CREATE TABLE IF NOT EXISTS question_embeddings (
            question_id TEXT NOT NULL REFERENCES question_bank(question_id),
            model TEXT NOT NULL, dimensions INTEGER NOT NULL CHECK (dimensions = 1536),
            text_hash TEXT NOT NULL, embedding vector(1536) NOT NULL,
            PRIMARY KEY (question_id, model, dimensions))''')
        with connection.cursor() as cursor:
            cursor.executemany('''INSERT INTO question_embeddings (question_id, model, dimensions, text_hash, embedding)
                VALUES (%s, %s, %s, %s, %s::vector)
                ON CONFLICT (question_id, model, dimensions) DO UPDATE SET
                    text_hash = EXCLUDED.text_hash, embedding = EXCLUDED.embedding''',
                [(qid, EMBEDDING_MODEL, DIMENSIONS, digest, json.dumps(vector, allow_nan=False))
                 for qid, digest, vector in vectors])
            cursor.execute('''SELECT question_id, text_hash, embedding::text FROM question_embeddings
                WHERE model=%s AND dimensions=%s AND question_id = ANY(%s)''',
                (EMBEDDING_MODEL, DIMENSIONS, [row[0] for row in vectors]))
            actual = {qid: (digest, json.loads(value)) for qid, digest, value in cursor.fetchall()}
            if len(actual) != len(vectors):
                raise ValueError('Embedding verification failed')
            for qid, digest, expected in vectors:
                actual_digest, vector = actual[qid]
                if actual_digest != digest or len(vector) != DIMENSIONS or not all(
                    math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-8) for a, b in zip(vector, expected, strict=True)
                ):
                    raise ValueError('Embedding verification failed')
    return len(vectors)


def main() -> None:
    load_dotenv(Path(__file__).resolve().parent.parent / '.env')
    url = os.getenv('QUESTION_DB_NEO_URL') or os.getenv('QUESTION_STATS_DATABASE_URL')
    if not url:
        raise SystemExit('Configure QUESTION_DB_NEO_URL before syncing embeddings.')
    try:
        questions = load_local_questions()
        vectors = read_vectors(questions)
        with psycopg.connect(url, connect_timeout=10) as connection:
            count = sync_embeddings(connection, questions, vectors)
        print(f'Uploaded and verified {count} question embeddings.')
    except Exception as exc:
        raise SystemExit(f'Embedding sync failed ({type(exc).__name__}); no partial upload was committed.') from None


if __name__ == '__main__':
    main()
