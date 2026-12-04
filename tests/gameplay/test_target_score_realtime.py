import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest
from models import RoomSettings
from services.room_service import RoomService
from storage.room_repository import RoomRepository

APP = '''
import streamlit as st
from pathlib import Path
from unittest.mock import Mock
from storage.room_repository import RoomRepository
from services.room_service import RoomService
from services.game_service import GameService
from ui.host_flow import HostFlow
rooms = RoomService(RoomRepository(Path(st.session_state.path)))
if st.session_state.get('route') == 'game':
    st.write('Game started')
else:
    HostFlow(rooms, Mock(), GameService(rooms))._render_lobby()
'''


class TargetScoreRealtimeTests(unittest.TestCase):
    def test_three_player_default_after_second_guest_joins(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rooms.json'
            rooms = RoomService(RoomRepository(path))
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False, emoji='😀')
            app = AppTest.from_string(APP)
            app.session_state.path = str(path)
            app.session_state.host_flow = {'room_code': room.room_code}
            app.run()
            rooms.add_player(room, 'Guest one', emoji='🐸')
            app.run()
            self.assertEqual(app.number_input[0].value, 10)
            rooms.add_player(room, 'Guest two', emoji='🐱')
            app.run()
            self.assertEqual(app.number_input[0].value, 100)
            next(button for button in app.button if button.label == 'Start game').click().run()
            saved = rooms.get_room_by_code(room.room_code)
            self.assertEqual(saved.settings.max_score, 100)
            self.assertEqual(saved.game_state['max_score'], 100)
