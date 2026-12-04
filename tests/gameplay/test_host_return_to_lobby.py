import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from models import RoomSettings
from services.game_service import GameService
from services.reconnect_service import ReconnectService
from services.room_service import RoomService
from storage.room_repository import RoomRepository


APP = '''
import streamlit as st
from pathlib import Path
from unittest.mock import patch
from services.room_service import RoomService
from storage.room_repository import RoomRepository
from ui.routing import Router
rooms = RoomService(RoomRepository(Path(st.session_state.path)))
with patch('ui.routing.RoomService', return_value=rooms), \\
     patch('ui.host_flow.pick_emoji', return_value='😀'):
    Router().render()
'''


class HostReturnToLobbyTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'rooms.json'
        self.rooms = RoomService(RoomRepository(self.path))
        self.room = self.rooms.create_room('Host', 'Room', RoomSettings(), is_private=False, emoji='😀')
        self.rooms.add_player(self.room, 'Guest', emoji='🐸')
        self.app = AppTest.from_string(APP, default_timeout=15)
        self.app.session_state.path = str(self.path)
        self.app.session_state.route = 'host'
        self.app.session_state.host_flow = {'step': 'lobby', 'room_code': self.room.room_code, 'host_name': 'Host'}
        self.app.session_state.player_profile = {'room_code': self.room.room_code,
                                                 'player_id': self.room.host_id, 'name': 'Host'}
        self.app.run()

    def test_change_room_preserves_host_and_returns_to_same_lobby(self):
        token = self.app.session_state.reconnect_token
        self.app.button(key='lobby_change_room').click().run()
        self.assertEqual(self.app.session_state.reconnect_token, token)
        self.app.button(key='host_return_to_room').click().run()
        self.assertEqual(self.app.session_state.host_flow['room_code'], self.room.room_code)
        self.assertEqual(self.app.session_state.host_flow['step'], 'lobby')
        saved = self.rooms.get_room_by_code(self.room.room_code)
        self.assertEqual(saved.host_id, self.room.host_id)
        self.assertEqual(len(saved.players), 2)
        self.assertIsNotNone(ReconnectService(self.rooms.repository).resolve(token))

    def test_main_menu_can_return_to_lobby_or_started_game(self):
        self.app.button(key='lobby_change_room').click().run()
        self.app.button(key='room_name_back').click().run()
        self.assertIn('Return to lobby', [button.label for button in self.app.button])
        self.app.button(key='entry_return_game').click().run()
        self.assertEqual(self.app.session_state.host_flow['step'], 'lobby')
        self.app.button(key='lobby_change_room').click().run()
        self.app.button(key='room_name_back').click().run()
        GameService(self.rooms).start_game(self.room)
        self.app.run()
        self.app.button(key='entry_return_game').click().run()
        self.assertEqual(self.app.session_state.route, 'game')
        self.assertEqual(self.app.session_state.active_room_code, self.room.room_code)

    def test_refresh_after_change_room_restores_host_lobby(self):
        token = self.app.session_state.reconnect_token
        self.app.button(key='lobby_change_room').click().run()
        source = '''
import streamlit as st
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from services.room_service import RoomService
from storage.room_repository import RoomRepository
from ui.routing import Router
rooms = RoomService(RoomRepository(Path(st.session_state.path)))
with patch('ui.routing.RoomService', return_value=rooms), \\
     patch('ui.routing.render_realtime', return_value=SimpleNamespace(credential=st.session_state.browser_token, invalid=False)):
    Router().render()
'''
        refreshed = AppTest.from_string(source, default_timeout=15)
        refreshed.session_state.path = str(self.path)
        refreshed.session_state.browser_token = token
        refreshed.run()
        self.assertFalse(refreshed.exception)
        self.assertEqual(refreshed.session_state.route, 'host')
        self.assertEqual(refreshed.session_state.player_profile['player_id'], self.room.host_id)
        self.assertEqual(refreshed.session_state.host_flow['step'], 'lobby')

    def test_joining_another_room_revokes_previous_token(self):
        old_token = self.app.session_state.reconnect_token
        self.app.button(key='lobby_change_room').click().run()
        other = self.rooms.create_room('Other', 'Other room', RoomSettings(), is_private=False, emoji='🐱')
        player = self.rooms.add_player(other, 'Host', emoji='😀')
        self.app.session_state.route = 'entry'
        self.app.session_state.player_profile = {'room_code': other.room_code,
                                                 'player_id': player.player_id, 'name': player.name}
        self.app.run()
        reconnect = ReconnectService(self.rooms.repository)
        self.assertIsNone(reconnect.resolve(old_token))
        self.assertEqual(reconnect.resolve(self.app.session_state.reconnect_token)[1].player_id, player.player_id)

    def test_old_connection_invalid_message_does_not_revoke_new_token(self):
        old_token = self.app.session_state.reconnect_token
        old_identity = self.app.session_state.reconnect_identity
        other = self.rooms.create_room('Other', 'Other room', RoomSettings(), is_private=False, emoji='🐱')
        player = self.rooms.add_player(other, 'Host', emoji='😀')
        source = '''
import streamlit as st
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from services.room_service import RoomService
from storage.room_repository import RoomRepository
from ui.routing import Router
rooms = RoomService(RoomRepository(Path(st.session_state.path)))
with patch('ui.routing.RoomService', return_value=rooms), \\
     patch('ui.routing.render_realtime', return_value=SimpleNamespace(credential=None, invalid=st.session_state.old_token)):
    Router().render()
'''
        app = AppTest.from_string(source, default_timeout=15)
        app.session_state.path = str(self.path)
        app.session_state.old_token = old_token
        app.session_state.reconnect_token = old_token
        app.session_state.reconnect_identity = old_identity
        app.session_state.player_profile = {'room_code': other.room_code,
                                            'player_id': player.player_id, 'name': player.name}
        app.session_state.route = 'entry'
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state.player_profile['player_id'], player.player_id)
        self.assertIsNotNone(ReconnectService(self.rooms.repository).resolve(app.session_state.reconnect_token))
