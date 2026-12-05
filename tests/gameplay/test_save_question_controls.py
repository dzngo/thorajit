"""The compact bookmark preserves save and undo behavior."""
import unittest

from streamlit.testing.v1 import AppTest


APP = '''
import streamlit as st
from types import SimpleNamespace
from unittest.mock import Mock
from ui.game_flow import GameFlow
if 'game' not in st.session_state:
    st.session_state.game = {'round': 1, 'question': {'question_id': 'q1', 'question': 'Question?'},
                             'saved_questions_by_player': {}}
flow = GameFlow(Mock(), Mock(), Mock())
flow._store_state = lambda *args, **kwargs: None
flow._flush_events = lambda *args, **kwargs: None
flow._render_save_question(SimpleNamespace(room_code='TEST'), st.session_state.game, 'a', 'b')
'''


class SaveQuestionControlsTests(unittest.TestCase):
    def test_hot_seat_question_has_no_save_action(self):
        app = AppTest.from_string(APP.replace("'round': 1,", "'game_style': 'hot_seat', 'round': 1,")).run()
        self.assertEqual(len(app.get('popover')), 0)
        self.assertFalse(any('Save this question' in button.label for button in app.button))
        self.assertTrue(any('Question?' in item.value for item in app.get('html')))

    def test_bookmark_saves_and_removes_question(self):
        app = AppTest.from_string(APP).run()
        self.assertEqual(app.button(key='save_TEST_b').label, 'Save this question for my next turn')
        self.assertEqual(app.get('popover')[0].proto.popover.label, 'Question?')
        app.button(key='save_TEST_b').click().run()
        self.assertEqual(len(app.session_state.game['saved_questions_by_player']['b']), 1)
        self.assertTrue(any('Question saved for your next turn!' in toast.value for toast in app.get('toast')))
        self.assertEqual(app.button(key='unsave_TEST_b').label, 'Remove saved question')
        app.button(key='unsave_TEST_b').click().run()
        self.assertEqual(app.session_state.game['saved_questions_by_player']['b'], [])
        self.assertTrue(any('Question removed from your saved list.' in toast.value for toast in app.get('toast')))
        self.assertFalse(app.exception)


if __name__ == '__main__':
    unittest.main()
