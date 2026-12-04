"""Exercise consecutive standard rounds with scores carried between them."""
import copy
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from ui.game_flow import GameFlow


class MultiRoundScoringTests(unittest.TestCase):
    def test_deep_round_outcomes_and_accumulated_scores(self):
        flow = GameFlow(Mock(), Mock(), Mock())
        ids = ('story', 'a', 'b', 'c', 'd')
        room = SimpleNamespace(players=[SimpleNamespace(player_id=pid) for pid in ids],
                               settings=SimpleNamespace(max_score=100))
        options = [{'label': 'T', 'kind': 'true', 'owner_id': 'story'}] + [
            {'label': pid.upper(), 'kind': 'listener', 'owner_id': pid} for pid in ids[1:]
        ]
        state = {'scores': dict.fromkeys(ids, 0), 'selected_level': 'deep',
                 'multiple_choice': {'options': options}, 'completed_rounds': []}
        cases = [
            # Two correct: c is wrong, and nobody picks c's decoy.
            ({'a': 'T', 'b': 'T', 'c': 'A', 'd': 'A'}, {'story': 4, 'a': 8, 'b': 4, 'c': 0, 'd': 0}),
            # Nobody correct; each listener attracts exactly one decoy vote.
            ({'a': 'B', 'b': 'A', 'c': 'D', 'd': 'C'}, {'story': 0, 'a': 4, 'b': 4, 'c': 4, 'd': 4}),
            # One correct; b, c and d all choose a's decoy.
            ({'a': 'T', 'b': 'A', 'c': 'A', 'd': 'A'}, {'story': 6, 'a': 12, 'b': 0, 'c': 0, 'd': 0}),
            ({'a': 'T', 'b': 'T', 'c': 'T', 'd': 'T'}, {'story': 0, 'a': 2, 'b': 2, 'c': 2, 'd': 2}),
        ]
        accumulated = dict.fromkeys(ids, 0)
        for number, (guesses, expected) in enumerate(cases, 1):
            with self.subTest(round=number):
                state['round'] = number
                state['listener_guesses'] = {pid: {'label': label} for pid, label in guesses.items()}
                before = copy.deepcopy(state['scores'])
                result = flow._compute_scoring(room, state, 'story')
                self.assertEqual(result['deltas'], expected)
                for pid in ids:
                    accumulated[pid] += expected[pid]
                    self.assertEqual(state['scores'][pid] - before[pid], expected[pid])
                self.assertEqual(state['scores'], accumulated)
                if number == 1:
                    self.assertNotIn('c', result['correct'])
                    self.assertEqual(result['decoy_picks']['c'], 0)
                flow._record_completed_round(room, state, 'story', result)
        self.assertEqual(len(state['completed_rounds']), 4)


if __name__ == '__main__':
    unittest.main()
