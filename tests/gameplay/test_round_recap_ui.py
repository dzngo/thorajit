"""Completed-round recap uses each player's local navigation state."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from streamlit.testing.v1 import AppTest

from services.two_player_game import judge_answer
from ui.game_flow import GameFlow


APP = '''
from types import SimpleNamespace
from unittest.mock import Mock
from ui.game_flow import GameFlow
players = [SimpleNamespace(player_id='a', name='Alex', emoji='🐸'),
           SimpleNamespace(player_id='b', name='Sam', emoji='🦊')]
room = SimpleNamespace(room_code='TEST', players=players, game_state={})
state = {'scores': {'a': 3, 'b': 2}, 'completed_rounds': [
    {'round': 1, 'theme': 'Travel', 'level': 'shallow', 'question': 'Where next?',
     'options': [{'label':'A', 'text':'Paris', 'kind':'true', 'owner_id':'a'},
                 {'label':'B', 'text':'Rome', 'kind':'listener', 'owner_id':'b'}],
     'guesses': {'b': {'label':'A'}}},
    {'round': 2, 'theme': 'Friends', 'level': 'deep', 'question': 'What matters?',
     'storyteller_id':'b', 'listener_id':'a', 'answers': {'a':'Trust', 'b':'Kindness'}, 'correct':True},
    {'round': 3, 'options': []},
]}
GameFlow(Mock(), Mock(), Mock())._render_results(room, state, False)
'''


class RoundRecapTests(unittest.TestCase):
    def test_navigation_reveal_two_player_and_old_round(self):
        app = AppTest.from_string(APP).run()
        app.button(key='TEST_open_recap').click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any('Where next?' in e.value for e in app.get('html')))
        self.assertTrue(any('Paris' in e.value and 'Rome' in e.value for e in app.get('html')))
        app.button(key='TEST_recap_next').click().run()
        markup = ' '.join(e.value for e in app.get('html'))
        self.assertIn('What matters?', markup)
        self.assertIn('Kindness', markup)
        self.assertIn('Trust', markup)
        app.selectbox(key='TEST_recap_round').select(2).run()
        self.assertTrue(any('question was not saved' in e.value for e in app.caption))
        self.assertTrue(any('answers were not saved' in e.value for e in app.info))
        app.button(key='TEST_recap_back').click().run()
        self.assertIn('Final scoreboard', [e.value for e in app.header])
        self.assertFalse(app.exception)

    def test_round_snapshots_are_saved(self):
        flow = GameFlow(Mock(), Mock(), Mock())
        room = SimpleNamespace(players=[SimpleNamespace(player_id='a'), SimpleNamespace(player_id='b')])
        state = {'round': 1, 'question': {'question': 'Where next?'}, 'multiple_choice': {'options': []},
                 'selected_theme': 'Travel', 'selected_level': 'shallow'}
        flow._record_completed_round(room, state, 'a', {})
        self.assertEqual(state['completed_rounds'][0]['question'], 'Where next?')
        pair = {'round': 1, 'question': {'question': 'What matters?'}, 'selected_level': 'deep',
                'answer_submissions': {'a': 'Trust', 'b': 'Kindness'}, 'scores': {'a': 0, 'b': 0},
                'max_score': 10}
        judge_answer(pair, 'a', 'b', 'exactly')
        self.assertEqual(pair['completed_rounds'][0]['question'], 'What matters?')
        self.assertEqual(pair['completed_rounds'][0]['answers'], {'a': 'Trust', 'b': 'Kindness'})


if __name__ == '__main__':
    unittest.main()
