import pytest

from app.services import llm


def test_kill_switch_blocks_llm_calls(monkeypatch):
    monkeypatch.setattr(llm.settings, "ai_enabled", False)
    monkeypatch.setattr(llm.settings, "groq_api_key", "key")
    with pytest.raises(llm.LLMNotConfigured):
        llm.chat(None, [], purpose="test")
