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
from unittest.mock import Mock, patch
from storage.room_repository import RoomRepository
from services.room_service import RoomService
from services.game_service import GameService
from ui.game_flow import GameFlow
rooms = RoomService(RoomRepository(Path(st.session_state.path)))
with patch('ui.game_flow.QuestionEvents', return_value=Mock()):
    GameFlow(rooms, GameService(rooms), Mock()).render()
'''

class HotSeatUITests(unittest.TestCase):
    def test_vote_and_skip_through_four_player_screens(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rooms.json'
            repo = RoomRepository(path)
            rooms = RoomService(repo)
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False, emoji='😀')
            for i, emoji in enumerate(('🐸', '🐱', '🐻')):
                rooms.add_player(room, f'Guest {i}', emoji=emoji)
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            state = copy.deepcopy(room.game_state)
            storyteller = state['storyteller_order'][0]
            state.update(phase='hot_seat_voting', selected_level='deep', selected_theme='Random 🎲',
                         question={'question_id': 'q', 'question': 'Question?', 'question_en': 'Question?'},
                         hot_seat_vote_id='v', hot_seat_votes={})
            game.set_state(room, state)
            apps = {}
            for p in room.players:
                app = AppTest.from_string(APP, default_timeout=10)
                app.session_state.path = str(path)
                app.session_state.active_room_code = room.room_code
                app.session_state.player_profile = {'player_id': p.player_id, 'name': p.name}
                app.run()
                self.assertFalse(app.exception)
                apps[p.player_id] = app
            listeners = [p.player_id for p in room.players if p.player_id != storyteller]
            self.assertNotIn('Take', [b.label for b in apps[storyteller].button])
            for pid, choice in zip(listeners, ('take', 'take', 'pass')):
                apps[pid].run().button(key=f'{room.room_code}_vote_{choice}').click().run()
                self.assertFalse(apps[pid].exception)
            self.assertEqual(repo.get_by_code(room.room_code).game_state['phase'], 'answer_entry')
            host = apps[storyteller].run()
            self.assertNotIn('Edit question', [b.label for b in host.button])
            self.assertTrue(host.text_area)
            host.text_area[0].input('An unfinished answer').run()
            host.button(key=f'{room.room_code}_hot_keep_playing').click().run()
            self.assertFalse(host.session_state.hot_skip_popover)
            self.assertEqual(host.text_area[0].value, 'An unfinished answer')
            self.assertEqual(repo.get_by_code(room.room_code).game_state['phase'], 'answer_entry')
            for pid in listeners:
                listener = apps[pid].run()
                self.assertTrue(listener.text_area)
                self.assertNotIn(f'{room.room_code}_hot_skip_confirm', [b.key for b in listener.button])
            host.button(key=f'{room.room_code}_hot_skip_confirm').click().run()
            self.assertFalse(host.exception)
            result = repo.get_by_code(room.room_code).game_state
            self.assertEqual(result['phase'], 'reveal')
            self.assertEqual([result['scores'][pid] for pid in listeners], [1, 1, 1])
            self.assertEqual(result['scores'][storyteller], 0)

    def test_lobby_disables_hot_seat_until_four_players(self):
        source = '''
import streamlit as st
from pathlib import Path
from unittest.mock import Mock
from storage.room_repository import RoomRepository
from services.room_service import RoomService
from ui.host_flow import HostFlow
rooms = RoomService(RoomRepository(Path(st.session_state.path)))
HostFlow(rooms, Mock(), Mock())._render_lobby()
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rooms.json'
            rooms = RoomService(RoomRepository(path))
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False, emoji='😀')
            for i, emoji in enumerate(('🐸', '🐱')): rooms.add_player(room, f'Guest {i}', emoji=emoji)
            app = AppTest.from_string(source, default_timeout=10)
            app.session_state.path = str(path)
            app.session_state.host_flow = {'room_code': room.room_code}
            app.run()
            self.assertTrue(app.button(key=f'{room.room_code}_style_hot_seat').disabled)
            rooms.add_player(room, 'Guest 3', emoji='🐻')
            app.run()
            self.assertFalse(app.button(key=f'{room.room_code}_style_hot_seat').disabled)
            app.button(key=f'{room.room_code}_style_hot_seat').click().run()
            self.assertEqual(rooms.get_room_by_code(room.room_code).settings.game_style, 'hot_seat')
            self.assertFalse(app.exception)

    def test_theme_selection_samples_question_for_all_voters(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rooms.json'
            repo = RoomRepository(path)
            rooms = RoomService(repo)
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False, emoji='😀')
            for i, emoji in enumerate(('🐸', '🐱', '🐻')): rooms.add_player(room, f'Guest {i}', emoji=emoji)
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            storyteller = room.game_state['storyteller_order'][0]
            player = next(p for p in room.players if p.player_id == storyteller)
            app = AppTest.from_string(APP, default_timeout=15)
            app.session_state.path = str(path)
            app.session_state.active_room_code = room.room_code
            app.session_state.player_profile = {'player_id': storyteller, 'name': player.name}
            app.run()
            self.assertEqual(repo.get_by_code(room.room_code).game_state['phase'], 'theme_selection')
            self.assertTrue(any('cannot change' in warning.value.lower() for warning in app.warning))
            app.button(key=f'{room.room_code}_hot_vibe_cancel').click().run()
            self.assertEqual(repo.get_by_code(room.room_code).game_state['phase'], 'theme_selection')
            self.assertFalse(app.session_state.hot_vibe_popover)
            app.button(key=f'{room.room_code}_hot_vibe_confirm').click().run()
            self.assertFalse(app.exception)
            state = repo.get_by_code(room.room_code).game_state
            self.assertEqual(state['phase'], 'hot_seat_voting')
            self.assertTrue(state['question']['question_en'])
            self.assertNotIn('Confirm question', [b.label for b in app.button])

    def test_rejected_question_keeps_same_theme_and_level(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rooms.json'
            repo = RoomRepository(path)
            rooms = RoomService(repo)
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False, emoji='😀')
            for i, emoji in enumerate(('🐸', '🐱', '🐻')): rooms.add_player(room, f'Guest {i}', emoji=emoji)
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            storyteller = room.game_state['storyteller_order'][0]
            player = next(p for p in room.players if p.player_id == storyteller)
            state = copy.deepcopy(room.game_state)
            state.update(phase='hot_seat_rejected', selected_theme='Random 🎲', selected_level='deep',
                         question={'question_id': 'old', 'question': 'Old?', 'question_en': 'Old?'},
                         hot_seat_vote_id='old-vote', hot_seat_votes={})
            game.set_state(room, state)
            app = AppTest.from_string(APP, default_timeout=15)
            app.session_state.path = str(path)
            app.session_state.active_room_code = room.room_code
            app.session_state.player_profile = {'player_id': storyteller, 'name': player.name}
            app.run()
            self.assertNotIn(f'{room.room_code}_hot_change', [b.key for b in app.button])
            self.assertEqual(app.button(key=f'{room.room_code}_hot_continue').label, 'Next')
            app.button(key=f'{room.room_code}_hot_continue').click().run()
            self.assertFalse(app.exception)
            updated = repo.get_by_code(room.room_code).game_state
            self.assertEqual(updated['phase'], 'hot_seat_voting')
            self.assertEqual((updated['selected_theme'], updated['selected_level']), ('Random 🎲', 'deep'))
            self.assertNotEqual(updated['hot_seat_vote_id'], 'old-vote')

    def test_listener_can_immediately_move_rejected_question_to_next_vote(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rooms.json'
            repo = RoomRepository(path)
            rooms = RoomService(repo)
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False, emoji='😀')
            for i, emoji in enumerate(('🐸', '🐱', '🐻')): rooms.add_player(room, f'Guest {i}', emoji=emoji)
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            storyteller = room.game_state['storyteller_order'][0]
            listener = next(p for p in room.players if p.player_id != storyteller)
            state = copy.deepcopy(room.game_state)
            state.update(phase='hot_seat_rejected', selected_theme='Random 🎲', selected_level='deep',
                         question={'question_id': 'old', 'question': 'Old?', 'question_en': 'Old?'},
                         hot_seat_vote_id='old-vote', hot_seat_votes={})
            game.set_state(room, state)
            app = AppTest.from_string(APP, default_timeout=15)
            app.session_state.path = str(path)
            app.session_state.active_room_code = room.room_code
            app.session_state.player_profile = {'player_id': listener.player_id, 'name': listener.name}
            app.run().button(key=f'{room.room_code}_hot_continue').click().run()
            self.assertFalse(app.exception)
            updated = repo.get_by_code(room.room_code).game_state
            self.assertEqual(updated['phase'], 'hot_seat_voting')
            self.assertNotEqual(updated['hot_seat_vote_id'], 'old-vote')
            self.assertEqual((updated['selected_theme'], updated['selected_level']), ('Random 🎲', 'deep'))

    def test_rejected_question_stays_until_each_player_selects_next(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rooms.json'
            repo = RoomRepository(path)
            rooms = RoomService(repo)
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False, emoji='😀')
            for i, emoji in enumerate(('🐸', '🐱', '🐻')): rooms.add_player(room, f'Guest {i}', emoji=emoji)
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            state = copy.deepcopy(room.game_state)
            storyteller_id = state['storyteller_order'][0]
            state.update(phase='hot_seat_rejected', selected_theme='Random 🎲', selected_level='deep',
                         question={'question_id': 'old', 'question': 'Old question?', 'question_en': 'Old question?'},
                         hot_seat_vote_id='old-vote', hot_seat_votes={})
            game.set_state(room, state)
            apps = []
            for player in room.players:
                app = AppTest.from_string(APP, default_timeout=15)
                app.session_state.path = str(path)
                app.session_state.active_room_code = room.room_code
                app.session_state.player_profile = {'player_id': player.player_id, 'name': player.name}
                app.run()
                apps.append(app)
            apps[1].button(key=f'{room.room_code}_hot_continue').click().run()
            self.assertEqual(repo.get_by_code(room.room_code).game_state['phase'], 'hot_seat_voting')
            for app in (apps[0], apps[2], apps[3]):
                app.run()
                self.assertIn(f'{room.room_code}_hot_continue', [b.key for b in app.button])
                self.assertNotIn(f'{room.room_code}_vote_take', [b.key for b in app.button])
            next_index = next(i for i in (0, 2, 3) if room.players[i].player_id != storyteller_id)
            waiting_index = next(i for i in (0, 2, 3) if i != next_index)
            apps[next_index].button(key=f'{room.room_code}_hot_continue').click().run()
            self.assertIn(f'{room.room_code}_vote_take', [b.key for b in apps[next_index].button])
            apps[waiting_index].run()
            self.assertIn(f'{room.room_code}_hot_continue', [b.key for b in apps[waiting_index].button])
