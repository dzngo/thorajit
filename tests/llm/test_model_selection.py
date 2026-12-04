import unittest
from unittest.mock import Mock, patch

from models import SUPPORTED_LLM_MODELS
from services.llm_loader import get_llm


class ModelSelectionTests(unittest.TestCase):
    @patch('services.llm_loader._get_secret', return_value='test-key')
    def test_saved_base_model_and_presets_resolve(self, _secret):
        saved = get_llm('gemini-3.5-flash-lite')
        self.assertEqual(saved.model_name, 'gemini-3.5-flash-lite')
        preset = get_llm('gemini-3.5-flash-lite-minimal')
        self.assertEqual(preset.model_name, 'gemini-3.5-flash-lite')
        self.assertEqual(preset._reasoning_effort, 'minimal')

    @patch('services.llm_loader._get_secret', return_value='test-key')
    def test_all_selectable_models_initialize(self, _secret):
        for name in SUPPORTED_LLM_MODELS:
            with self.subTest(model=name):
                get_llm(name)

    @patch('services.llm_loader._get_secret', return_value='test-key')
    @patch('services.llm_loader.OpenAI')
    def test_preset_sends_provider_model_and_reasoning(self, client, _secret):
        client.return_value.chat.completions.create.return_value = Mock(output_text='ok')
        llm = get_llm('gemini-3.5-flash-lite-minimal')
        self.assertEqual(llm.complete_text([{'role': 'user', 'content': 'hello'}]), 'ok')
        client.return_value.chat.completions.create.assert_called_once_with(
            model='gemini-3.5-flash-lite', messages=[{'role': 'user', 'content': 'hello'}],
            reasoning_effort='minimal',
        )

    @patch('services.llm_loader._get_secret', return_value='test-key')
    @patch('services.llm_loader.OpenAI')
    def test_openai_preset_sends_reasoning_to_responses(self, client, _secret):
        client.return_value.responses.parse.return_value = Mock(output_parsed='ok')
        llm = get_llm('gpt-5.4-mini-high')
        llm.parse_structured([], str)
        client.return_value.responses.parse.assert_called_once_with(
            model='gpt-5.4-mini', input=[], text_format=str, reasoning={'effort': 'high'},
        )

    def test_unknown_model_still_rejected(self):
        with self.assertRaises(NotImplementedError):
            get_llm('not-a-real-model')


if __name__ == '__main__':
    unittest.main()
