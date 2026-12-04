import hashlib
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from services.assisted_sampling import DIMENSIONS, VectorCacheError, retrieve_similar, validate_vector_cache


class NeonEmbeddingTests(unittest.TestCase):
    def setUp(self):
        self.candidates = [{'id': 'a', 'text': 'Alpha?'}, {'id': 'b', 'text': 'Beta?'}]
        self.environment = patch.dict('os.environ', {
            'WGY_ENV': 'production', 'QUESTION_DB_NEO_URL': 'postgresql://example', 'OPENAI_API_KEY': 'test-key',
        }, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)

    @patch('psycopg.connect')
    def test_preflight_accepts_matching_vectors_and_rejects_stale(self, connect):
        db = connect.return_value.__enter__.return_value
        db.execute.return_value.fetchall.return_value = [(q['id'], hashlib.sha256(q['text'].encode()).hexdigest())
                                                          for q in self.candidates]
        validate_vector_cache(self.candidates)
        db.execute.return_value.fetchall.return_value[0] = ('a', 'outdated')
        with self.assertRaises(VectorCacheError):
            validate_vector_cache(self.candidates)

    @patch('services.assisted_sampling.OpenAI')
    @patch('psycopg.connect')
    def test_production_search_sends_only_eligible_ids_and_returns_ranked_ids(self, connect, client):
        db = connect.return_value.__enter__.return_value
        db.execute.return_value.fetchall.return_value = [('b',), ('a',)]
        client.return_value.embeddings.create.return_value = SimpleNamespace(
            data=[SimpleNamespace(embedding=[1.0] + [0.0] * (DIMENSIONS - 1))])
        self.assertEqual(retrieve_similar('internal search', self.candidates), ['b', 'a'])
        sql, args = db.execute.call_args.args
        self.assertIn('ORDER BY v.embedding <=>', sql)
        self.assertEqual(args[0], ['a', 'b'])
        self.assertEqual(args[1], [hashlib.sha256(q['text'].encode()).hexdigest() for q in self.candidates])

    @patch('psycopg.connect', side_effect=RuntimeError('sensitive connection details'))
    def test_connection_errors_are_redacted(self, _connect):
        with self.assertRaisesRegex(VectorCacheError, '^Production vector database is unavailable$'):
            validate_vector_cache(self.candidates)


if __name__ == '__main__':
    unittest.main()
