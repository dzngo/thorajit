"""Standard scoring covers every correctness outcome and depth."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from ui.game_flow import GameFlow


class StandardScoringTests(unittest.TestCase):
    def test_base_points_and_decoy_bonus(self):
        flow = GameFlow(Mock(), Mock(), Mock())
        room = SimpleNamespace(
            players=[SimpleNamespace(player_id=pid) for pid in ('story', 'a', 'b', 'c')],
            settings=SimpleNamespace(max_score=100),
        )
        options = [
            {'label': 'T', 'kind': 'true', 'owner_id': 'story'},
            {'label': 'A', 'kind': 'listener', 'owner_id': 'a'},
        ]
        cases = [
            ('one correct', {'a': 'T', 'b': 'A', 'c': 'A'}, (3, 5, 0, 0)),
            ('multiple correct', {'a': 'T', 'b': 'T', 'c': 'A'}, (2, 3, 2, 0)),
            ('everyone correct', {'a': 'T', 'b': 'T', 'c': 'T'}, (0, 1, 1, 1)),
            ('nobody correct', {'b': 'A', 'c': 'A'}, (0, 3, 1, 1)),
            ('early reveal', {'a': 'T'}, (3, 3, 0, 0)),
            ('no guesses', {}, (0, 1, 1, 1)),
        ]
        for level, multiplier in (('shallow', 1), ('deep', 2)):
            for label, guesses, expected in cases:
                with self.subTest(level=level, outcome=label):
                    state = {
                        'scores': dict.fromkeys(('story', 'a', 'b', 'c'), 0),
                        'selected_level': level,
                        'multiple_choice': {'options': options},
                        'listener_guesses': {pid: {'label': choice} for pid, choice in guesses.items()},
                    }
                    result = flow._compute_scoring(room, state, 'story')
                    wanted = {pid: points * multiplier for pid, points in zip(state['scores'], expected)}
                    self.assertEqual(state['scores'], wanted)
                    self.assertEqual(result['deltas'], wanted)


if __name__ == '__main__':
    unittest.main()
