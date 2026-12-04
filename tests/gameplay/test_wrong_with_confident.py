import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from ui.game_flow import GameFlow


class IncorrectGuessStatisticsTests(unittest.TestCase):
    def setUp(self):
        self.flow = GameFlow(Mock(), Mock(), Mock())
        self.room = SimpleNamespace(players=[
            SimpleNamespace(player_id='a', name='Alex'),
            SimpleNamespace(player_id='b', name='Bea'),
            SimpleNamespace(player_id='c', name='Cam'),
        ])

    def test_tied_lowest_accuracy_winners_are_shown(self):
        state = {'completed_rounds': [
            {'storyteller_id': 'c', 'listener_ids': ['a', 'b'],
             'guesses': {'a': {'label': 'A'}, 'b': {'label': 'B'}}, 'correct_listener_ids': []},
            {'storyteller_id': 'b', 'listener_ids': ['a', 'c'],
             'guesses': {'a': {'label': 'B'}}, 'correct_listener_ids': []},
            # A forced reveal with no guess is not an incorrect guess.
            {'storyteller_id': 'c', 'listener_ids': ['a', 'b'],
             'guesses': {'b': {'label': 'A'}}, 'correct_listener_ids': []},
        ]}
        stats = self.flow._compute_game_statistics(self.room, state)
        wrong = stats['wrong_with_confident']
        self.assertEqual(wrong['names'], ['Alex', 'Bea'])
        self.assertEqual(self.flow._format_accuracy_names(wrong), 'Alex - 0%; Bea - 0%')
        rendered = self.flow._build_arcade_statistics_html(self.room, state)
        self.assertIn('Alex - 0%; Bea - 0%', rendered)
        self.assertIn('Lowest correct-guess accuracy', rendered)

    def test_tied_accuracy_with_different_incorrect_counts(self):
        state = {'completed_rounds': [
            {'storyteller_id': 'c', 'listener_ids': ['a', 'b'],
             'guesses': {'a': {'label': 'A'}, 'b': {'label': 'B'}}, 'correct_listener_ids': []},
            {'storyteller_id': 'b', 'listener_ids': ['a', 'c'],
             'guesses': {'a': {'label': 'B'}}, 'correct_listener_ids': []},
        ]}
        stat = self.flow._compute_game_statistics(self.room, state)['wrong_with_confident']
        self.assertEqual(self.flow._format_accuracy_names(stat), 'Alex - 0%; Bea - 0%')

    def test_group_score_counts_only_submitted_guesses(self):
        state = {'completed_rounds': [{'storyteller_id': 'c', 'listener_ids': ['a', 'b'],
                                      'guesses': {'a': {'label': 'A'}}, 'correct_listener_ids': ['a']}]}
        self.assertEqual(self.flow._compute_game_statistics(self.room, state)['group_telepathy_score'], 100)
        state['completed_rounds'][0].update(guesses={}, correct_listener_ids=[])
        self.assertIsNone(self.flow._compute_game_statistics(self.room, state)['group_telepathy_score'])
        self.assertIn('Not enough data.', self.flow._build_arcade_statistics_html(self.room, state))

    def test_no_guesses_has_no_winner(self):
        state = {'completed_rounds': [{'listener_ids': ['a', 'b'], 'guesses': {}, 'correct_listener_ids': []}]}
        stat = self.flow._compute_game_statistics(self.room, state)['wrong_with_confident']
        self.assertEqual(self.flow._format_accuracy_names(stat), 'Not enough data.')


if __name__ == '__main__':
    unittest.main()
