import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

from models import RoomSettings
from services.room_service import RoomService, RoomSettingsConflictError
from storage.room_repository import RoomRepository
from ui.host_flow import HostFlow


class TargetScoreWidgetSyncTests(unittest.TestCase):
    def test_target_edit_rejects_concurrent_player_count_change(self):
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False)
            rooms.add_player(room, 'Guest')
            rooms.update_max_score(room, 10, customized=False)
            stale = rooms.get_room_by_code(room.room_code)
            rooms.add_player(room, 'Third')
            with self.assertRaises(RoomSettingsConflictError):
                rooms.update_max_score(stale, 15, expected_max_score=10, expected_two_player=True)
            saved = rooms.get_room_by_code(room.room_code)
            self.assertEqual(saved.settings.max_score, 10)
            self.assertFalse(saved.settings.max_score_customized)

    def test_delayed_two_player_callback_cannot_restore_old_target(self):
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False, emoji='😀')
            rooms.add_player(room, 'Guest', emoji='🐸')
            rooms.update_max_score(room, 10, customized=False)
            flow = HostFlow(rooms, Mock(), Mock())
            state = {'host_flow': {'room_code': room.room_code}}
            with patch('ui.host_flow.st') as st, patch('ui.host_flow.host_roster', return_value=None), \
                    patch('ui.host_flow.common.show_room_summary'), patch('ui.host_flow.common.rerun'), \
                    patch('ui.common.get_flow_state', return_value=state['host_flow']):
                st.session_state = state
                st.container.return_value = MagicMock()
                st.columns.return_value = (Mock(), Mock())
                for column in st.columns.return_value:
                    column.button.return_value = False
                st.button.return_value = False
                flow._render_lobby_settings = Mock(return_value=False)
                flow._render_lobby()
                old_callback = st.number_input.call_args.kwargs['on_change']
                old_key = st.number_input.call_args.kwargs['key']
                rooms.add_player(room, 'Third', emoji='🐱')
                rooms.update_max_score(room, 100, customized=False)
                state[f'host_lobby_observed_score_{room.room_code}'] = 100
                state[old_key] = 10
                old_callback()
            saved = rooms.get_room_by_code(room.room_code)
            self.assertEqual(saved.settings.max_score, 100)
            self.assertFalse(saved.settings.max_score_customized)

    def test_old_browser_widget_value_does_not_override_automatic_default(self):
        with tempfile.TemporaryDirectory() as directory:
            rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
            room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False, emoji='😀')
            rooms.add_player(room, 'Guest', emoji='🐸')
            flow = HostFlow(rooms, Mock(), Mock())
            state = {'host_flow': {'room_code': room.room_code},
                     f'host_lobby_max_score_{room.room_code}_two': 100,
                     f'host_lobby_observed_score_{room.room_code}': 100}
            with patch('ui.host_flow.st') as st, patch('ui.host_flow.host_roster', return_value=None), \
                    patch('ui.host_flow.common.show_room_summary'), patch('ui.host_flow.common.rerun'), \
                    patch('ui.common.get_flow_state', return_value=state['host_flow']):
                st.session_state = state
                st.container.return_value = MagicMock()
                st.columns.return_value = (Mock(), Mock())
                for column in st.columns.return_value:
                    column.button.return_value = False
                st.button.return_value = False
                st.number_input.return_value = 100  # Browser still has the previous value.
                flow._render_lobby_settings = Mock(return_value=False)
                flow._render_lobby()
            saved = rooms.get_room_by_code(room.room_code)
            self.assertEqual(saved.settings.max_score, 10)
            self.assertFalse(saved.settings.max_score_customized)
