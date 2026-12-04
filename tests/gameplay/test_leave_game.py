import copy
import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from models import PlayerRole, RoomSettings
from services.game_service import GameService, LeaveWouldEndGame
from services.room_service import RoomService
from storage.room_repository import RoomRepository


class LeaveGameTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'rooms.json'
        self.rooms = RoomService(RoomRepository(self.path))
        self.game = GameService(self.rooms)

    def create_game(self, count):
        room = self.rooms.create_room('Alex', 'Friends', RoomSettings(), is_private=False, emoji='😀')
        for name, emoji in [('Bea', '🐱'), ('Cee', '🐸'), ('Dee', '🦊')][:count-1]:
            self.rooms.add_player(room, name, emoji=emoji)
        self.game.start_game(room)
        return room

    def test_threshold_requires_confirmation_before_any_change(self):
        for count in (2, 3):
            with self.subTest(players=count):
                if count == 3:
                    self.rooms = RoomService(RoomRepository(self.path.with_name('other.json')))
                    self.game = GameService(self.rooms)
                room = self.create_game(count)
                original = copy.deepcopy(room.to_dict())
                with self.assertRaises(LeaveWouldEndGame):
                    self.game.leave_game(room, room.players[-1].player_id)
                self.assertEqual(self.rooms.get_room_by_code(room.room_code).to_dict(), original)
                self.game.leave_game(room, room.players[-1].player_id, confirm_end=True)
                self.assertEqual(room.game_state['phase'], 'results')
                self.assertTrue(room.game_state['no_winner'])
                self.assertEqual(len(room.players), count - 1)

    def test_host_leaves_and_transfers_host_without_ending_four_player_game(self):
        room = self.create_game(4)
        old_host = room.host_id
        self.game.leave_game(room, old_host)
        self.assertEqual(len(room.players), 3)
        self.assertNotEqual(room.host_id, old_host)
        self.assertEqual(next(p for p in room.players if p.player_id == room.host_id).role, PlayerRole.HOST)
        self.assertNotEqual(room.game_state['phase'], 'results')

    def test_live_scoreboard_excludes_departed_players_but_keeps_their_history(self):
        room = self.create_game(4)
        departed = room.players[-1]
        state = copy.deepcopy(room.game_state)
        state['scores'][departed.player_id] = 9
        self.game.set_state(room, state)
        self.game.leave_game(room, departed.player_id)
        source = '''
import streamlit as st
from pathlib import Path
from unittest.mock import Mock
from services.room_service import RoomService
from services.game_service import GameService
from storage.room_repository import RoomRepository
from ui.game_flow import GameFlow
rooms=RoomService(RoomRepository(Path(st.session_state.path)))
GameFlow(rooms,GameService(rooms),Mock()).render()
'''
        app = AppTest.from_string(source)
        app.session_state.path = str(self.path)
        app.session_state.active_room_code = room.room_code
        app.session_state.player_profile = {'player_id':room.host_id, 'name':room.host_name}
        app.run()
        app.button(key=f'{room.room_code}_open_scores').click().run()
        scoreboards = [item.value for item in app.get('html') if 'aria-label="Player scores"' in item.value]
        self.assertEqual(len(scoreboards), 1)
        self.assertNotIn(departed.name, scoreboards[0])
        self.assertEqual(room.game_state['scores'][departed.player_id], 9)
        self.assertIn(departed.player_id, room.game_state['departed_players'])
        self.assertFalse(app.exception)

    def test_simultaneous_departure_requires_fresh_end_game_confirmation(self):
        room = self.create_game(4)
        stale = self.rooms.get_room_by_code(room.room_code)
        self.game.leave_game(room, room.players[-1].player_id)
        candidate = stale.players[-2].player_id
        with self.assertRaises(LeaveWouldEndGame):
            self.game.leave_game(stale, candidate)
        latest = self.rooms.get_room_by_code(room.room_code)
        self.assertEqual(len(latest.players), 3)
        self.assertNotEqual(latest.game_state['phase'], 'results')
        self.game.leave_game(latest, candidate, confirm_end=True)
        self.assertEqual(latest.game_state['phase'], 'results')

    def test_listener_departure_invalidates_guesses_for_their_answer(self):
        room = self.create_game(4)
        ids = [p.player_id for p in room.players]
        state = copy.deepcopy(room.game_state)
        state.update(phase='guessing', storyteller_order=ids, turn_index=0,
                     multiple_choice={'options': [{'label':'A','owner_id':ids[0],'kind':'true','text':'Coffee'},
                                                  {'label':'B','owner_id':ids[1],'kind':'listener','text':'Tea'},
                                                  {'label':'C','owner_id':ids[2],'kind':'listener','text':'Walk'},
                                                  {'label':'D','owner_id':ids[3],'kind':'listener','text':'Music'}]},
                     listener_guesses={ids[2]:{'label':'B'}, ids[3]:{'label':'A'}})
        self.game.set_state(room,state)
        self.game.leave_game(room, ids[1])
        self.assertNotIn('B', [o['label'] for o in room.game_state['multiple_choice']['options']])
        self.assertNotIn(ids[2], room.game_state['listener_guesses'])
        self.assertIn(ids[2], room.game_state['invalidated_guesses'])
        self.assertIn(ids[3], room.game_state['listener_guesses'])

    def test_storyteller_departure_restarts_unfinished_turn(self):
        room = self.create_game(4)
        ids = [p.player_id for p in room.players]
        state = copy.deepcopy(room.game_state)
        state.update(phase='answer_entry', storyteller_order=ids, turn_index=0,
                     question={'question':'Question?'}, answer_submissions={ids[0]:'Coffee'})
        self.game.set_state(room,state)
        self.game.leave_game(room, ids[0])
        self.assertEqual(room.game_state['phase'], 'theme_selection')
        self.assertEqual(room.game_state['storyteller_order'][room.game_state['turn_index']], ids[1])
        self.assertFalse(room.game_state['answer_submissions'])
        self.assertIsNone(room.game_state['question'])

    def test_ui_warns_before_end_and_cancel_does_not_leave(self):
        room = self.create_game(3)
        player = room.players[-1]
        source = '''
import streamlit as st
from pathlib import Path
from unittest.mock import Mock
from services.room_service import RoomService
from services.game_service import GameService
from storage.room_repository import RoomRepository
from ui.game_flow import GameFlow
rooms=RoomService(RoomRepository(Path(st.session_state.path)))
room=rooms.get_room_by_code(st.session_state.code)
GameFlow(rooms,GameService(rooms),Mock())._render_leave_game(room)
'''
        app = AppTest.from_string(source)
        app.session_state.path = str(self.path)
        app.session_state.code = room.room_code
        app.session_state.player_profile = {'player_id':player.player_id}
        app.session_state.leave_game_popover = True
        app.run()
        self.assertTrue(any('only two players' in x.value for x in app.warning))
        app.button(key='cancel_leave_game').click().run()
        self.assertFalse(app.session_state.leave_game_popover)
        self.assertEqual(len(self.rooms.get_room_by_code(room.room_code).players), 3)
        self.assertNotEqual(self.rooms.get_room_by_code(room.room_code).game_state['phase'], 'results')
        app.session_state.leave_game_popover = True
        app.run()
        app.button(key='confirm_leave_game').click().run()
        self.assertEqual(app.session_state.route, 'entry')
        self.assertEqual(self.rooms.get_room_by_code(room.room_code).game_state['phase'], 'results')
        self.assertFalse(app.exception)

    def test_remaining_player_sees_results_after_confirmed_departure(self):
        room = self.create_game(3)
        ids = [p.player_id for p in room.players]
        state = copy.deepcopy(room.game_state)
        state.update(phase='answer_entry', storyteller_order=ids, turn_index=0,
                     question={'question':'Question?'}, answer_submissions={})
        self.game.set_state(room, state)
        source = '''
import streamlit as st
from pathlib import Path
from unittest.mock import Mock
from services.room_service import RoomService
from services.game_service import GameService
from storage.room_repository import RoomRepository
from ui.game_flow import GameFlow
rooms=RoomService(RoomRepository(Path(st.session_state.path)))
GameFlow(rooms,GameService(rooms),Mock()).render()
'''
        app = AppTest.from_string(source)
        app.session_state.path = str(self.path)
        app.session_state.active_room_code = room.room_code
        app.session_state.player_profile = {'player_id':ids[0], 'name':'Alex'}
        app.run()
        self.assertIn('Your answer', [h.value for h in app.header])
        self.game.leave_game(room, ids[2], confirm_end=True)
        app.run()
        self.assertIn('Final scoreboard', [h.value for h in app.header])
        self.assertTrue(any('only two players remain' in x.value for x in app.caption))
        self.assertFalse(app.exception)


if __name__ == '__main__':
    unittest.main()
