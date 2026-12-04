"""Slow answer suggestions recover without losing the player's draft."""
import unittest
from streamlit.testing.v1 import AppTest


APP = '''
import streamlit as st
from types import SimpleNamespace
from unittest.mock import Mock
from ui.game_flow import GameFlow
llm = Mock()
llm.suggest_answer.side_effect = RuntimeError('unavailable')
flow = GameFlow(Mock(), Mock(), llm)
room = SimpleNamespace(room_code='TEST', settings=SimpleNamespace(language='en'))
st.text_area('Your answer', key='draft')
flow._render_answer_actions(room=room, state={'game_mode': 'standard'}, question='Question?',
    current_player_id='b', storyteller_name='Alex', current_level='deep', submissions={},
    input_key='draft', prefill_key='prefill', editing_key='editing', storyteller_id='a')
'''


class SlowActionUITests(unittest.TestCase):
    def test_suggestion_failure_restores_controls_and_draft(self):
        app = AppTest.from_string(APP).run()
        app.text_area(key='draft').input('My own answer').run()
        app.button(key='TEST_suggest_answer_b').click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.text_area(key='draft').value, 'My own answer')
        self.assertFalse(app.button(key='TEST_suggest_answer_b').disabled)
        self.assertTrue(any('unavailable' in error.value for error in app.error))


if __name__ == '__main__':
    unittest.main()
