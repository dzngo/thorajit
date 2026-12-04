import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from models import RoomSettings
from services.game_service import GameService
from services.room_service import RoomService
from storage.room_repository import RoomRepository


APP = '''
import streamlit as st
from pathlib import Path
from unittest.mock import Mock
from services.game_service import GameService
from services.room_service import RoomService
from storage.room_repository import RoomRepository
from ui.game_flow import GameFlow
rooms = RoomService(RoomRepository(Path(st.session_state.path)))
GameFlow(rooms, GameService(rooms), Mock()).render()
'''


class EndGameConflictTests(unittest.TestCase):
    def test_host_ends_an_in_progress_round(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rooms.json'
            rooms = RoomService(RoomRepository(path))
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False)
            rooms.add_player(room, 'Guest')
            GameService(rooms).start_game(room)
            app = AppTest.from_string(APP)
            app.session_state.path = str(path)
            app.session_state.active_room_code = room.room_code
            app.session_state.player_profile = {'player_id': room.host_id, 'name': room.host_name}
            app.run()
            app.button(key=f'{room.room_code}_open_settings').click().run()
            app.button(key='host_end_game').click().run()
            self.assertFalse(any('The game changed while you were making that choice' in e.value for e in app.error))
            self.assertEqual(rooms.get_room_by_code(room.room_code).game_state['phase'], 'results')

    def test_simultaneous_update_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rooms.json'
            rooms = RoomService(RoomRepository(path))
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False)
            rooms.add_player(room, 'Guest')
            GameService(rooms).start_game(room)
            race_app = APP.replace(
                'GameFlow(rooms, GameService(rooms), Mock()).render()',
                '''
class RacingGameService(GameService):
    def set_state(self, room, state):
        def concurrent_action(latest):
            latest.game_state['scores'][latest.host_id] = 7
        self.room_service.repository.update(room.room_code, concurrent_action)
        return super().set_state(room, state)
GameFlow(rooms, RacingGameService(rooms), Mock()).render()
''')
            app = AppTest.from_string(race_app)
            app.session_state.path = str(path)
            app.session_state.active_room_code = room.room_code
            app.session_state.player_profile = {'player_id': room.host_id, 'name': room.host_name}
            app.run()
            app.button(key=f'{room.room_code}_open_settings').click().run()
            app.button(key='host_end_game').click().run()
            self.assertTrue(any('The game changed while you were making that choice' in e.value for e in app.error))
            saved = rooms.get_room_by_code(room.room_code).game_state
            self.assertNotEqual(saved['phase'], 'results')
            self.assertEqual(saved['scores'][room.host_id], 7)
