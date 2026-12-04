import copy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from streamlit.testing.v1 import AppTest

from models import RoomSettings
from services.game_service import GameService
from services.question_bank import has_vietnamese_template, load_questions
from services.room_service import RoomService
from storage.room_repository import RoomRepository
from ui.game_flow import GameFlow


class VietnameseBankRuntimeTests(unittest.TestCase):
    def test_local_bank_translations_cover_every_question_and_preserve_roles(self):
        questions = load_questions()
        self.assertTrue(questions)
        self.assertTrue(all(has_vietnamese_template(q) for q in questions))

    @patch('ui.game_flow.st')
    def test_sampling_uses_approved_template_and_english_canonical(self, _st):
        bank = [
            {'id': 'missing', 'text': 'Missing?', 'level': 'deep', 'themes': ['friends']},
            {'id': 'q', 'text': 'What does [PLAYER] like?',
             'display_template': 'What does [STORYTELLER] think [PLAYER] likes?',
             'display_template_vi': '[STORYTELLER] nghĩ [PLAYER] thích gì?',
             'level': 'deep', 'themes': ['friends']},
        ]
        players = [SimpleNamespace(player_id='a', name='Alex'), SimpleNamespace(player_id='b', name='Bea')]
        room = SimpleNamespace(players=players, settings=SimpleNamespace(language='vn'))
        state = {'storyteller_order': ['a'], 'turn_index': 0, 'selected_theme': 'Friends 🤝', 'selected_level': 'deep'}
        llm = Mock()
        flow = GameFlow(Mock(), Mock(), llm)
        flow._save_state = Mock()
        with patch('ui.game_flow.load_questions', return_value=bank):
            self.assertTrue(flow._prepare_question(room, state, 'prefill', notify=False))
        self.assertEqual(state['question']['question'], 'Alex nghĩ Bea thích gì?')
        self.assertEqual(state['question']['question_en'], 'What does Alex think Bea likes?')
        llm.translate_text_with_trace.assert_not_called()

    def test_missing_and_invalid_placeholders_are_not_eligible(self):
        original = {'text': 'What about [PLAYER] and [STORYTELLER]?'}
        self.assertFalse(has_vietnamese_template(original))
        self.assertFalse(has_vietnamese_template(dict(original, display_template_vi='[STORYTELLER] nghĩ gì?')))
        self.assertTrue(has_vietnamese_template(dict(original, display_template_vi='[PLAYER] và [STORYTELLER]?')))

    def test_first_change_uses_vietnamese_bank_in_room_ui(self):
        source = """
import streamlit as st
from pathlib import Path
from unittest.mock import Mock, patch
from storage.room_repository import RoomRepository
from services.room_service import RoomService
from services.game_service import GameService
from ui.game_flow import GameFlow
bank = [{'id': 'new', 'text': 'What does [STORYTELLER] like?',
         'display_template_vi': '[STORYTELLER] thích gì?', 'level': 'deep', 'themes': []}]
rooms = RoomService(RoomRepository(Path(st.session_state.path)))
llm = Mock()
llm.translate_text_with_trace.side_effect = RuntimeError('translation must not run')
with patch('ui.game_flow.load_questions', return_value=bank), patch('ui.game_flow.QuestionEvents', return_value=Mock()):
    GameFlow(rooms, GameService(rooms), llm).render()
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rooms.json'
            repo = RoomRepository(path)
            rooms = RoomService(repo)
            room = rooms.create_room('Alex', 'Friends', RoomSettings(language='vn'), is_private=False, emoji='😀')
            rooms.add_player(room, 'Bea', emoji='🐱')
            game = GameService(rooms)
            game.start_game(room)
            state = copy.deepcopy(room.game_state)
            state.update(storyteller_order=[room.host_id, room.players[1].player_id], turn_index=0,
                         phase='question_selection', selected_level='deep', selected_theme='Random 🎲',
                         question={'question': 'Câu hỏi trước?', 'question_en': 'Previous question?',
                                   'question_id': 'old', 'source': 'bank'})
            game.set_state(room, state)
            app = AppTest.from_string(source, default_timeout=15)
            app.session_state.path = str(path)
            app.session_state.active_room_code = room.room_code
            app.session_state.player_profile = {'player_id': room.host_id, 'name': 'Alex'}
            app.run().button(key=f'{room.room_code}_question_change').click().run()
            self.assertFalse(app.exception)
            question = repo.get_by_code(room.room_code).game_state['question']
            self.assertEqual(question['question'], 'Alex thích gì?')
            self.assertEqual(question['question_en'], 'What does Alex like?')
            self.assertEqual(question['question_id'], 'new')

    def test_confirm_unchanged_vietnamese_keeps_canonical_without_translation(self):
        source = '''
import streamlit as st
from pathlib import Path
from unittest.mock import Mock, patch
from storage.room_repository import RoomRepository
from services.room_service import RoomService
from services.game_service import GameService
from ui.game_flow import GameFlow
rooms = RoomService(RoomRepository(Path(st.session_state.path)))
llm = Mock()
llm.translate_text_with_trace.side_effect = RuntimeError("translation must not run")
with patch('ui.game_flow.QuestionEvents', return_value=Mock()):
    GameFlow(rooms, GameService(rooms), llm).render()
'''
        with tempfile.TemporaryDirectory() as directory:
            repo = RoomRepository(Path(directory) / 'rooms.json')
            rooms = RoomService(repo)
            room = rooms.create_room('Alex', 'Friends', RoomSettings(language='vn'), is_private=False, emoji='😀')
            rooms.add_player(room, 'Bea', emoji='🐱')
            game = GameService(rooms)
            game.start_game(room)
            state = copy.deepcopy(room.game_state)
            state.update(storyteller_order=[room.host_id, room.players[1].player_id], turn_index=0,
                         phase='question_selection', selected_level='deep', selected_theme='Random 🎲',
                         question={'question': 'Alex thích gì?', 'question_en': 'What does Alex like?',
                                   'question_id': 'q', 'source': 'bank'})
            game.set_state(room, state)
            app = AppTest.from_string(source, default_timeout=15)
            app.session_state.path = str(Path(directory) / 'rooms.json')
            app.session_state.active_room_code = room.room_code
            app.session_state.player_profile = {'player_id': room.host_id, 'name': 'Alex'}
            app.run()
            self.assertFalse(app.exception)
            app.button(key=f'{room.room_code}_question_confirm').click().run()
            self.assertFalse(app.exception)
            saved = repo.get_by_code(room.room_code).game_state
            self.assertEqual(saved['question']['question_en'], 'What does Alex like?')
            self.assertEqual(saved['phase'], 'answer_entry')


if __name__ == '__main__':
    unittest.main()
