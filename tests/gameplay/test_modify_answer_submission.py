import copy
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


class ModifyAnswerSubmissionTests(unittest.TestCase):
    def test_modify_withdraws_submission_until_player_submits_again(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rooms.json'
            rooms = RoomService(RoomRepository(path))
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False)
            guest = rooms.add_player(room, 'Guest')
            other = rooms.add_player(room, 'Other')
            game = GameService(rooms)
            game.start_game(room)
            state = copy.deepcopy(room.game_state)
            state.update(phase='answer_entry', question={'question': 'Question?'},
                         storyteller_order=[room.host_id, guest.player_id, other.player_id], turn_index=0)
            game.set_state(room, state)

            def session(player):
                app = AppTest.from_string(APP)
                app.session_state.path = str(path)
                app.session_state.active_room_code = room.room_code
                app.session_state.player_profile = {'player_id': player.player_id, 'name': player.name}
                return app.run()

            host = session(room.players[0])
            guest_app = session(guest)
            host.text_area[0].input('Original answer').run()
            host.button(key=f'{room.room_code}_submit_answer_{room.host_id}').click().run()
            host.button(key=f'{room.room_code}_modify_answer_{room.host_id}').click().run()
            saved = rooms.get_room_by_code(room.room_code).game_state
            self.assertNotIn(room.host_id, saved['answer_submissions'])
            self.assertEqual(host.text_area[0].value, 'Original answer')
            reconnected_host = session(room.players[0])
            self.assertEqual(reconnected_host.text_area[0].value, 'Original answer')
            host.text_area[0].input('Revised answer').run()
            guest_app.run()
            self.assertTrue(any('Answers submitted' in item.value and '0 of 3' in item.value for item in guest_app.get('html')))
            guest_app.text_area[0].input('Guest answer').run()
            guest_app.button(key=f'{room.room_code}_submit_answer_{guest.player_id}').click().run()
            saved = rooms.get_room_by_code(room.room_code).game_state
            self.assertEqual(saved['phase'], 'answer_entry')
            self.assertEqual(saved['answer_submissions'], {guest.player_id: 'Guest answer'})
            other_app = session(other)
            other_app.text_area[0].input('Other answer').run()
            other_app.button(key=f'{room.room_code}_submit_answer_{other.player_id}').click().run()
            self.assertEqual(rooms.get_room_by_code(room.room_code).game_state['phase'], 'answer_entry')
            host.run()
            self.assertEqual(host.text_area[0].value, 'Revised answer')
            host.button(key=f'{room.room_code}_submit_answer_{room.host_id}').click().run()
            saved = rooms.get_room_by_code(room.room_code).game_state
            self.assertEqual(saved['answer_submissions'][room.host_id], 'Revised answer')
            self.assertNotIn(room.host_id, saved.get('answer_drafts', {}))
            self.assertEqual(saved['phase'], 'guessing')
