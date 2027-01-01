import sys
import types
import unittest
from unittest.mock import MagicMock, patch

# Provide lightweight stubs when optional SDK packages are not installed in test env
if "dotenv" not in sys.modules:
    dotenv_stub = types.ModuleType("dotenv")
    dotenv_stub.load_dotenv = lambda *a, **kw: None
    sys.modules["dotenv"] = dotenv_stub

if "openai" not in sys.modules:
    openai_stub = types.ModuleType("openai")
    openai_stub.OpenAI = MagicMock
    sys.modules["openai"] = openai_stub

import config
from src import ai_service


class TestAIServiceBaseURL(unittest.TestCase):
    def _mock_openai_client(self):
        client = MagicMock()
        client.chat.completions.create.return_value = types.SimpleNamespace(
            choices=[types.SimpleNamespace(message=types.SimpleNamespace(content="ok"))]
        )
        return client

    def test_deepseek_uses_provider_or_global_base_url(self):
        mock_client = self._mock_openai_client()
        with patch.object(ai_service, "OpenAI", return_value=mock_client) as mock_cls:
            with patch.object(config, "API_BASE_URL", "https://relay.example.com/v1", create=True),                  patch.object(config, "DEEPSEEK_BASE_URL", "", create=True):
                res = ai_service._call_deepseek_api("hi", "k", "sys")
                self.assertEqual(res, "ok")
                mock_cls.assert_called_with(api_key="k", base_url="https://relay.example.com/v1")

            with patch.object(config, "API_BASE_URL", "https://relay.example.com/v1", create=True),                  patch.object(config, "DEEPSEEK_BASE_URL", "https://ds-relay.example.com/v1", create=True):
                ai_service._call_deepseek_api("hi", "k", "sys")
                mock_cls.assert_called_with(api_key="k", base_url="https://ds-relay.example.com/v1")

    def test_openai_uses_custom_base_url_or_default(self):
        mock_client = self._mock_openai_client()
        with patch.object(ai_service, "OpenAI", return_value=mock_client) as mock_cls:
            with patch.object(config, "API_BASE_URL", "https://relay.example.com/v1", create=True),                  patch.object(config, "OPENAI_BASE_URL", "", create=True):
                res = ai_service._call_openai_api("hi", "k", "sys")
                self.assertEqual(res, "ok")
                mock_cls.assert_called_with(api_key="k", base_url="https://relay.example.com/v1")

            with patch.object(config, "API_BASE_URL", "", create=True),                  patch.object(config, "OPENAI_BASE_URL", "", create=True):
                ai_service._call_openai_api("hi", "k", "sys")
                mock_cls.assert_called_with(api_key="k")

    def test_claude_uses_custom_base_url(self):
        fake_anthropic = types.ModuleType("anthropic")
        mock_client = MagicMock()
        mock_client.messages.create.return_value = types.SimpleNamespace(
            content=[types.SimpleNamespace(text="ok-claude")]
        )
        fake_anthropic.Anthropic = MagicMock(return_value=mock_client)

        with patch.dict(sys.modules, {"anthropic": fake_anthropic}):
            with patch.object(config, "API_BASE_URL", "", create=True),                  patch.object(config, "CLAUDE_BASE_URL", "https://claude-relay.example.com", create=True):
                res = ai_service._call_claude_api("hi", "k", "sys")
                self.assertEqual(res, "ok-claude")
                fake_anthropic.Anthropic.assert_called_with(
                    api_key="k", base_url="https://claude-relay.example.com"
                )


if __name__ == "__main__":
    unittest.main()
