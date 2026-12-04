import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from ui.game_flow import GameFlow


class BestImpostorTests(unittest.TestCase):
    def setUp(self):
        self.flow = GameFlow(Mock(), Mock(), Mock())
        self.room = SimpleNamespace(players=[SimpleNamespace(player_id=pid, name=name) for pid, name in
                                             [('t', 'Tess'), ('a', 'Alex'), ('b', 'Bea'), ('c', 'Cam')]])

    def test_rate_uses_other_submitted_guesses_when_decoy_was_available(self):
        rounds = [
            {'storyteller_id': 't', 'listener_ids': ['a', 'b', 'c'],
             'options': [{'label': 'T', 'owner_id': 't', 'kind': 'true'},
                         {'label': 'A', 'owner_id': 'a', 'kind': 'listener'},
                         {'label': 'B', 'owner_id': 'b', 'kind': 'listener'},
                         {'label': 'C', 'owner_id': 'c', 'kind': 'listener'}],
             'guesses': {'a': {'label': 'T'}, 'b': {'label': 'A'}}, 'correct_listener_ids': ['a']},
            {'storyteller_id': 'a', 'listener_ids': ['b', 'c'],
             'options': [{'label': 'T', 'owner_id': 'a', 'kind': 'true'},
                         {'label': 'B', 'owner_id': 'b', 'kind': 'listener'},
                         {'label': 'C', 'owner_id': 'c', 'kind': 'listener'}],
             'guesses': {'b': {'label': 'T'}, 'c': {'label': 'B'}}, 'correct_listener_ids': ['b']},
        ]
        state = {'completed_rounds': rounds}
        stats = self.flow._compute_game_statistics(self.room, state)
        # Alex: 1 of 1 eligible guesses; Bea: 1 of 2; Cam: 0 of 3.
        self.assertEqual(stats['best_impostor']['names'], ['Alex'])
        self.assertEqual(stats['best_impostor']['value'], 1.0)
        self.assertEqual(stats['best_impostor']['ratios']['Alex'], (1, 1))
        rendered = self.flow._build_arcade_statistics_html(self.room, state)
        self.assertIn('Highest decoy success rate', rendered)
        self.assertIn('Alex - 1/1', rendered)

    def test_zero_percent_is_valid_but_no_opportunities_are_not(self):
        state = {'completed_rounds': [{
            'storyteller_id': 't', 'listener_ids': ['a', 'b'],
            'options': [{'label': 'T', 'owner_id': 't', 'kind': 'true'},
                        {'label': 'A', 'owner_id': 'a', 'kind': 'listener'},
                        {'label': 'B', 'owner_id': 'b', 'kind': 'listener'}],
            'guesses': {'a': {'label': 'T'}, 'b': {'label': 'T'}}, 'correct_listener_ids': ['a', 'b'],
        }]}
        stat = self.flow._compute_game_statistics(self.room, state)['best_impostor']
        self.assertEqual(self.flow._format_decoy_ratio(stat), 'Alex - 0/1; Bea - 0/1')
        state['completed_rounds'][0]['guesses'] = {}
        stat = self.flow._compute_game_statistics(self.room, state)['best_impostor']
        self.assertEqual(self.flow._format_decoy_ratio(stat), 'Not enough data.')


if __name__ == '__main__':
    unittest.main()
