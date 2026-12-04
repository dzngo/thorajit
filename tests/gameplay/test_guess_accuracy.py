import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from ui.game_flow import GameFlow


class GuessAccuracyTests(unittest.TestCase):
    def setUp(self):
        self.flow = GameFlow(Mock(), Mock(), Mock())
        self.room = SimpleNamespace(players=[SimpleNamespace(player_id='a', name='Alex'),
                                             SimpleNamespace(player_id='b', name='Bea'),
                                             SimpleNamespace(player_id='c', name='Cam')])

    @staticmethod
    def round_with(guesses, correct):
        return {'listener_ids': ['a', 'b', 'c'], 'guesses': {pid: {'label': 'A'} for pid in guesses},
                'correct_listener_ids': correct}

    def test_ranks_by_percentage_not_count_and_ignores_missing_guesses(self):
        rounds = [self.round_with(['a', 'b'], ['a', 'b']) for _ in range(3)]
        rounds += [self.round_with(['a', 'b'], []), self.round_with(['b'], [])]
        stats = self.flow._compute_game_statistics(self.room, {'completed_rounds': rounds})
        self.assertEqual(stats['mind_reader']['names'], ['Alex'])
        self.assertEqual(stats['mind_reader']['value'], 0.75)
        self.assertEqual(stats['wrong_with_confident']['names'], ['Bea'])
        self.assertEqual(stats['wrong_with_confident']['value'], 0.6)
        self.assertEqual(self.flow._format_accuracy_names(stats['wrong_with_confident']), 'Bea - 60%')
        html = self.flow._build_arcade_statistics_html(self.room, {'completed_rounds': rounds})
        self.assertIn('Alex — 75%', html)
        self.assertIn('Lowest correct-guess accuracy', html)
        self.assertIn('Bea - 60%', html)

    def test_equal_exact_rates_tie_even_with_different_attempt_counts(self):
        rounds = [self.round_with(['a', 'b'], ['a', 'b'])]
        rounds += [self.round_with(['a', 'b'], []) for _ in range(2)]
        rounds += [self.round_with(['b'], ['b'])]
        rounds += [self.round_with(['b'], []) for _ in range(2)]
        stats = self.flow._compute_game_statistics(self.room, {'completed_rounds': rounds})
        self.assertEqual(stats['mind_reader']['names'], ['Alex', 'Bea'])
        self.assertEqual(stats['wrong_with_confident']['names'], ['Alex', 'Bea'])

    def test_zero_percent_is_valid_and_no_attempts_is_not(self):
        stats = self.flow._compute_game_statistics(self.room, {'completed_rounds': [self.round_with(['a'], [])]})
        self.assertEqual(stats['mind_reader'], {'names': ['Alex'], 'value': 0.0})
        self.assertEqual(stats['wrong_with_confident']['names'], ['Alex'])
        self.assertEqual(stats['wrong_with_confident']['value'], 0.0)


if __name__ == '__main__':
    unittest.main()
