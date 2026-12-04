"""Ensure the browser's initial score is the saved room score, not the minimum."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

from models import RoomSettings
from services.room_service import RoomService
from storage.room_repository import RoomRepository
from ui.host_flow import HostFlow


class TargetScoreInitialValueTests(unittest.TestCase):
    def test_widget_default_matches_room_score_in_both_modes(self):
        for player_count, expected in ((2, 10), (3, 100)):
            with self.subTest(player_count=player_count), tempfile.TemporaryDirectory() as directory:
                rooms = RoomService(RoomRepository(Path(directory) / 'rooms.json'))
                room = rooms.create_room('Host', 'Room', RoomSettings(), is_private=False, emoji='😀')
                for index in range(player_count - 1):
                    rooms.add_player(room, f'Guest {index}', emoji=('🐸', '🐱')[index])
                state = {'host_flow': {'room_code': room.room_code}}
                flow = HostFlow(rooms, Mock(), Mock())
                flow._render_lobby_settings = Mock(return_value=False)
                with patch('ui.host_flow.st') as st, patch('ui.host_flow.host_roster', return_value=None), \
                        patch('ui.host_flow.common.show_room_summary') as summary, \
                        patch('ui.common.get_flow_state', return_value=state['host_flow']):
                    st.session_state = state
                    st.container.return_value = MagicMock()
                    st.columns.return_value = (Mock(), Mock())
                    st.button.return_value = False
                    for column in st.columns.return_value:
                        column.button.return_value = False
                    flow._render_lobby()
                    self.assertEqual(st.number_input.call_args.kwargs['value'], expected)
                    self.assertEqual(summary.call_args.args[0].settings.max_score, expected)


if __name__ == '__main__':
    unittest.main()
