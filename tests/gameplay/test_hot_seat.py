import tempfile
import unittest
from pathlib import Path

from models import RoomSettings
from services.game_service import GameService, LeaveWouldEndGame
from services.room_service import RoomService
from storage.room_repository import RoomRepository


class HotSeatTests(unittest.TestCase):
    def test_hot_seat_requires_four_players_and_survives_start(self):
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Test', RoomSettings(), is_private=False)
            for i in range(2):
                rooms.add_player(room, f'Guest {i}')
            with self.assertRaises(ValueError):
                rooms.set_game_style(room, 'hot_seat')
            rooms.add_player(room, 'Guest 3')
            rooms.set_game_style(room, 'hot_seat')
            self.assertEqual(rooms.get_room_by_code(room.room_code).settings.game_style, 'hot_seat')
            GameService(rooms).start_game(room)
            self.assertEqual(room.game_state['game_style'], 'hot_seat')

    def test_vote_is_atomic_immutable_and_requires_majority(self):
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Test', RoomSettings(), is_private=False)
            for i in range(3):
                rooms.add_player(room, f'Guest {i}')
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            storyteller = room.game_state['storyteller_order'][0]
            listeners = [p.player_id for p in room.players if p.player_id != storyteller]
            state = dict(room.game_state, phase='hot_seat_voting', question={'question_id': 'q', 'question': 'Question?', 'question_en': 'Question?'}, hot_seat_vote_id='vote-1', hot_seat_votes={})
            game.set_state(room, state)
            with self.assertRaises(ValueError):
                game.cast_hot_seat_vote(room, storyteller, 'take', 'vote-1')
            copies = [rooms.get_room_by_code(room.room_code) for _ in listeners]
            game.cast_hot_seat_vote(copies[0], listeners[0], 'take', 'vote-1')
            with self.assertRaises(ValueError):
                game.cast_hot_seat_vote(copies[0], listeners[0], 'pass', 'vote-1')
            game.cast_hot_seat_vote(copies[1], listeners[1], 'take', 'vote-1')
            self.assertEqual(rooms.get_room_by_code(room.room_code).game_state['phase'], 'hot_seat_voting')
            game.cast_hot_seat_vote(copies[2], listeners[2], 'pass', 'vote-1')
            saved = rooms.get_room_by_code(room.room_code).game_state
            self.assertEqual(saved['phase'], 'answer_entry')
            self.assertEqual(len(saved['hot_seat_votes']), 3)

    def test_skip_awards_one_to_each_listener_and_ends_at_target(self):
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Test', RoomSettings(max_score=1, max_score_customized=True), is_private=False)
            for i in range(3): rooms.add_player(room, f'Guest {i}')
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            storyteller = room.game_state['storyteller_order'][0]
            state = dict(room.game_state, phase='answer_entry', question={'question_id': 'q', 'question': 'Q', 'question_en': 'Q'}, hot_seat_vote_id='v')
            game.set_state(room, state)
            with self.assertRaises(ValueError):
                game.skip_hot_seat_round(room, next(p.player_id for p in room.players if p.player_id != storyteller), 'v')
            game.skip_hot_seat_round(room, storyteller, 'v')
            state = room.game_state
            self.assertEqual(state['phase'], 'reveal')
            self.assertEqual(state['scores'][storyteller], 0)
            self.assertEqual(len(state['round_summary']['winners']), 3)
            self.assertTrue(all(state['scores'][p.player_id] == 1 for p in room.players if p.player_id != storyteller))
            with self.assertRaises(ValueError): game.skip_hot_seat_round(room, storyteller, 'v')

    def test_hot_seat_statistics_are_separate_and_retry_safe(self):
        from storage.question_events import QuestionEvents
        import sqlite3
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'events.sqlite3'
            events = QuestionEvents('development', path)
            events.initialize((('q', 'English question?'),))
            batch = [{'id': str(i), 'question_id': 'q', 'action': action} for i, action in enumerate(
                ['hot_seat_shown', 'hot_seat_vote_take', 'hot_seat_vote_take', 'hot_seat_vote_pass', 'hot_seat_approved', 'hot_seat_storyteller_skipped'])]
            events.record_many(batch)
            events.record_many(batch)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute('SELECT shown_count, hot_seat_shown_count, hot_seat_take_count, hot_seat_pass_count, hot_seat_approved_count, hot_seat_storyteller_skipped_count FROM question_counters WHERE question_id=?', ('q',)).fetchone(), (0, 1, 2, 1, 1, 1))

    def test_rejection_and_departures_use_current_listeners(self):
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Test', RoomSettings(), is_private=False)
            for i in range(4): rooms.add_player(room, f'Guest {i}')
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            storyteller = room.game_state['storyteller_order'][0]
            listeners = [p.player_id for p in room.players if p.player_id != storyteller]
            game.set_state(room, dict(room.game_state, phase='hot_seat_voting', question={'question_id': 'q'}, hot_seat_vote_id='v', hot_seat_votes={}))
            for pid, choice in zip(listeners[:3], ('take', 'pass', 'pass')):
                game.cast_hot_seat_vote(room, pid, choice, 'v')
            game.leave_game(room, listeners[3])
            self.assertEqual(room.game_state['phase'], 'hot_seat_rejected')
            self.assertEqual(len(room.players), 4)
            with self.assertRaises(LeaveWouldEndGame): game.leave_game(room, listeners[2])
            game.leave_game(room, listeners[2], confirm_end=True)
            self.assertEqual(room.game_state['phase'], 'results')
            self.assertEqual(len(room.game_state['winners']), 3)

    def test_lobby_reverts_to_classic_after_player_leaves(self):
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Test', RoomSettings(), is_private=False)
            for i in range(3): rooms.add_player(room, f'Guest {i}')
            rooms.set_game_style(room, 'hot_seat')
            rooms.remove_player(room, room.players[-1].player_id)
            self.assertEqual(room.settings.game_style, 'classic')

    def test_simultaneous_votes_are_all_retained(self):
        from concurrent.futures import ThreadPoolExecutor
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Test', RoomSettings(), is_private=False)
            for i in range(3): rooms.add_player(room, f'Guest {i}')
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            storyteller = room.game_state['storyteller_order'][0]
            listeners = [p.player_id for p in room.players if p.player_id != storyteller]
            game.set_state(room, dict(room.game_state, phase='hot_seat_voting', question={'question_id': 'q'}, hot_seat_vote_id='v', hot_seat_votes={}))
            stale_rooms = [rooms.get_room_by_code(room.room_code) for _ in listeners]
            with ThreadPoolExecutor(max_workers=3) as executor:
                list(executor.map(lambda pair: game.cast_hot_seat_vote(pair[0], pair[1], 'take', 'v'), zip(stale_rooms, listeners)))
            state = rooms.get_room_by_code(room.room_code).game_state
            self.assertEqual(len(state['hot_seat_votes']), 3)
            self.assertEqual(state['phase'], 'answer_entry')
            actions = [item['action'] for item in state['question_events_pending']]
            self.assertEqual(actions.count('hot_seat_approved'), 1)
            self.assertEqual(actions.count('hot_seat_vote_take'), 3)

    def test_only_storyteller_can_start_approved_question_once(self):
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Test', RoomSettings(), is_private=False)
            for i in range(3): rooms.add_player(room, f'Guest {i}')
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            storyteller = room.game_state['storyteller_order'][0]
            listener = next(p.player_id for p in room.players if p.player_id != storyteller)
            game.set_state(room, dict(room.game_state, phase='hot_seat_approved', question={'question_id': 'q'}, hot_seat_vote_id='v'))
            with self.assertRaises(ValueError): game.play_hot_seat_question(room, listener, 'v')
            game.play_hot_seat_question(room, storyteller, 'v')
            self.assertEqual(room.game_state['phase'], 'answer_entry')
            with self.assertRaises(ValueError): game.play_hot_seat_question(room, storyteller, 'v')

    def test_theme_and_level_cannot_change_after_voting_begins(self):
        from services.game_service import GameStateConflictError
        import copy
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Test', RoomSettings(), is_private=False)
            for i in range(3): rooms.add_player(room, f'Guest {i}')
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            state = copy.deepcopy(room.game_state)
            state.update(phase='hot_seat_rejected', selected_theme='Friends 🤝', selected_level='deep')
            game.set_state(room, state)
            changed = copy.deepcopy(room.game_state)
            changed.update(phase='theme_selection', selected_theme='Work 💼')
            with self.assertRaises(GameStateConflictError): game.set_state(room, changed)
            changed = copy.deepcopy(room.game_state)
            changed['selected_level'] = 'shallow'
            with self.assertRaises(GameStateConflictError): game.set_state(room, changed)

    def test_any_player_can_advance_rejected_vote_only_once(self):
        from services.game_service import GameStateConflictError
        import copy
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Test', RoomSettings(), is_private=False)
            for i in range(3): rooms.add_player(room, f'Guest {i}')
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            storyteller = room.game_state['storyteller_order'][0]
            listener = next(p.player_id for p in room.players if p.player_id != storyteller)
            state = copy.deepcopy(room.game_state)
            state.update(phase='hot_seat_rejected', selected_theme='Random 🎲', selected_level='deep', question={'question_id': 'q'}, hot_seat_vote_id='old')
            game.set_state(room, state)
            stale = rooms.get_room_by_code(room.room_code)
            game.advance_rejected_hot_seat(room, listener, 'old')
            self.assertEqual(room.game_state['phase'], 'question_generation')
            self.assertEqual(room.game_state['hot_seat_generation_owner'], listener)
            self.assertEqual((room.game_state['selected_theme'], room.game_state['selected_level']), ('Random 🎲', 'deep'))
            game.advance_rejected_hot_seat(stale, storyteller, 'old')
            self.assertNotIn(storyteller, stale.game_state.get('pending_hot_seat_rejections', {}))
            with self.assertRaises(GameStateConflictError): game.advance_rejected_hot_seat(stale, storyteller, 'old')

    def test_simultaneous_next_and_generation_recovery(self):
        import copy
        from concurrent.futures import ThreadPoolExecutor
        from services.game_service import GameStateConflictError
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Test', RoomSettings(), is_private=False)
            for i in range(3): rooms.add_player(room, f'Guest {i}')
            rooms.set_game_style(room, 'hot_seat')
            game = GameService(rooms)
            game.start_game(room)
            state = copy.deepcopy(room.game_state)
            state.update(phase='hot_seat_rejected', selected_theme='Random 🎲', selected_level='deep', question={'question_id': 'old'}, hot_seat_vote_id='v')
            game.set_state(room, state)
            players = [p.player_id for p in room.players[:2]]
            snapshots = [rooms.get_room_by_code(room.room_code) for _ in players]
            def advance(pair):
                try:
                    game.advance_rejected_hot_seat(pair[0], pair[1], 'v')
                    return True
                except GameStateConflictError:
                    return False
            with ThreadPoolExecutor(max_workers=2) as executor:
                outcomes = list(executor.map(advance, zip(snapshots, players)))
            self.assertEqual(outcomes, [True, True])
            saved = rooms.get_room_by_code(room.room_code)
            self.assertEqual(saved.game_state['phase'], 'question_generation')
            self.assertTrue(all(pid not in saved.game_state.get('pending_hot_seat_rejections', {}) for pid in players))
            old_owner = saved.game_state['hot_seat_generation_owner']
            replacement = next(pid for pid in players if pid != old_owner)
            old_room = rooms.get_room_by_code(room.room_code)
            stale = copy.deepcopy(saved.game_state)
            game.claim_hot_seat_generation(saved, replacement)
            self.assertEqual(saved.game_state['hot_seat_generation_owner'], replacement)
            with self.assertRaises(GameStateConflictError):
                game.set_state(old_room, dict(stale, phase='hot_seat_voting'))
