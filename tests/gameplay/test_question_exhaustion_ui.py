"""Question exhaustion remains understandable after Streamlit reruns."""
import unittest
from streamlit.testing.v1 import AppTest

APP = '''
import streamlit as st
from types import SimpleNamespace
from unittest.mock import Mock, patch
from ui.game_flow import GameFlow
if 'state' not in st.session_state:
    st.session_state.state = {'phase': 'question_generation', 'question': None,
        'question_autogen_attempted': True, 'selected_theme': 'Opinion 💭', 'selected_level': 'deep',
        'game_style': st.session_state.style, 'storyteller_order': ['story'], 'turn_index': 0,
        'question_seen_by_player': {'story': ['q']}, 'confirmed_question_ids': st.session_state.confirmed}
room = SimpleNamespace(room_code='TEST', settings=SimpleNamespace(language='en'))
flow = GameFlow(Mock(), Mock(), Mock())
flow._prepare_question = Mock(return_value=False)
flow._save_state = lambda *args, **kwargs: None
with patch('ui.game_flow.load_questions', return_value=[{'id': 'q', 'level': 'deep', 'themes': ['opinion']}]):
    flow._render_question_phase(room, st.session_state.state, 'story', st.session_state.player)
'''

class QuestionExhaustionUITests(unittest.TestCase):
    def app(self, style, player='story', confirmed=None):
        app = AppTest.from_string(APP)
        app.session_state.style = style
        app.session_state.player = player
        app.session_state.confirmed = confirmed or []
        return app.run()

    def test_classic_message_persists_and_offers_restart_when_possible(self):
        app = self.app('classic')
        for _ in range(2):
            self.assertTrue(any('No more unseen questions' in warning.value for warning in app.warning))
            self.assertIn('Restart my question pool', [button.label for button in app.button])
            app.run()
        self.assertFalse(app.exception)

    def test_hot_seat_explains_empty_pool_to_owner_and_listener(self):
        owner = self.app('hot_seat', confirmed=['q'])
        self.assertTrue(any('settings are locked' in warning.value for warning in owner.warning))
        self.assertNotIn('Restart my question pool', [button.label for button in owner.button])
        listener = self.app('hot_seat', player='listener', confirmed=['q'])
        self.assertTrue(any('No more unseen questions' in warning.value for warning in listener.warning))
        listener.run()
        self.assertTrue(any('No more unseen questions' in warning.value for warning in listener.warning))
        self.assertFalse(listener.exception)

if __name__ == '__main__':
    unittest.main()
