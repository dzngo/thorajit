"""Panel toggles stay local, while question-counter catalog reads are cached."""
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


APP = '''
import streamlit as st
from types import SimpleNamespace
from unittest.mock import Mock, patch
from ui.game_flow import GameFlow
st.session_state['full_runs'] = st.session_state.get('full_runs', 0) + 1
room = SimpleNamespace(room_code='TEST', players=[], game_state={}, started=True)
flow = GameFlow(Mock(), Mock(), Mock())
with patch('ui.game_flow.common.show_room_summary'), patch('ui.game_flow.common.show_player_scores'):
    flow._render_board(room, {'scores': {}}, None, 'Player', False, False)
'''


class PanelPerformanceTests(unittest.TestCase):
    def test_switching_panels_preserves_panel_state(self):
        app = AppTest.from_string(APP).run()
        app.button(key='TEST_open_scores').click().run()
        self.assertEqual(app.session_state['TEST_game_panel'], 'scores')
        app.button(key='TEST_open_settings').click().run()
        self.assertEqual(app.session_state['TEST_game_panel'], 'settings')
        self.assertFalse(app.exception)

    def test_counter_catalog_does_not_reload_on_each_rerun(self):
        from app import question_catalog_for_counters
        question_catalog_for_counters.clear()
        try:
            with patch('app.load_questions', return_value=[{'id': 'q', 'text': 'Question?'}]) as load:
                self.assertEqual(question_catalog_for_counters('production', 'test-db'), (('q', 'Question?'),))
                self.assertEqual(question_catalog_for_counters('production', 'test-db'), (('q', 'Question?'),))
                self.assertEqual(load.call_count, 1)
        finally:
            question_catalog_for_counters.clear()


if __name__ == '__main__':
    unittest.main()
