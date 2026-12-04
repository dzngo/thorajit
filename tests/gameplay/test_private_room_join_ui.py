"""Private rooms are joined by code and never shown in the public list."""
import unittest

from streamlit.testing.v1 import AppTest


APP = '''
import streamlit as st
from types import SimpleNamespace
from unittest.mock import Mock, patch
from ui.join_flow import JoinFlow
public = SimpleNamespace(room_code='PUBLI', name='Public', is_private=False, started=False,
                         updated_at=1, players=[], settings=SimpleNamespace(language='en', max_score=10), game_state={})
private = SimpleNamespace(room_code='SECRT', name='Secret', is_private=True,
                          started=st.session_state.get('started', False), updated_at=2,
                          players=[SimpleNamespace(player_id='a', name='Alex', emoji='😀')])
service = Mock()
service.list_rooms.return_value = [private, public] if st.session_state.get('public', True) else [private]
service.get_room_by_code.side_effect = lambda code: {'SECRT': private, 'PUBLI': public}.get(code)
with patch('ui.join_flow.pick_emoji', return_value='🐸'), patch('ui.join_flow.common.show_room_summary'):
    JoinFlow(service).render()
'''


class PrivateRoomJoinTests(unittest.TestCase):
    def test_public_list_excludes_private_and_empty_list_keeps_private_entry(self):
        app = AppTest.from_string(APP).run()
        self.assertEqual(app.selectbox[0].options, ['Public'])
        app.session_state.public = False
        app.run()
        self.assertEqual(len(app.selectbox), 0)
        self.assertIn('Join private room', [button.label for button in app.button])

    def test_code_validation_and_join(self):
        app = AppTest.from_string(APP).run()
        app.button(key='join_private_room').click().run()
        app.button(key='private_room_continue').click().run()
        self.assertIn('Enter the room code.', [error.value for error in app.error])
        app.text_input(key='private_room_code').input('PUBLI').run()
        app.button(key='private_room_continue').click().run()
        self.assertIn('Private room not found. Check the code and try again.', [error.value for error in app.error])
        app.text_input(key='private_room_code').input(' secrt ').run()
        app.button(key='private_room_continue').click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state.join_flow['step'], 'player_name')
        self.assertEqual(app.session_state.join_flow['candidate_room_code'], 'SECRT')
        app.button(key='player_name_back').click().run()
        self.assertEqual(app.session_state.join_flow['step'], 'private_room')

    def test_started_private_game_offers_resume(self):
        app = AppTest.from_string(APP).run()
        app.session_state.started = True
        app.button(key='join_private_room').click().run()
        app.text_input(key='private_room_code').input('SECRT').run()
        app.button(key='private_room_continue').click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state.join_flow['step'], 'reclaim_player')
        app.button(key='reclaim_back').click().run()
        self.assertEqual(app.session_state.join_flow['step'], 'private_room')


if __name__ == '__main__':
    unittest.main()
