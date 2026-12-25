from unittest.mock import patch

import httpx
import pytest

from app.assistant.exceptions import (
    AssistantException,
    AssistantTimeoutException,
    AssistantUnavailableException,
)
from app.assistant.service_impl import GeminiAssistantService
from app.core.config import get_settings

POST = "app.assistant.service_impl.httpx.post"


def reply(status, body):
    return httpx.Response(status, json=body, request=httpx.Request("POST", "http://llm"))


def ask():
    return GeminiAssistantService(get_settings()).ask("What is a savings account?")


def test_answer():
    body = {"candidates": [{"content": {"parts": [{"text": "An account to save money."}]}}]}

    with patch(POST, return_value=reply(200, body)):
        assert ask() == "An account to save money."


@pytest.mark.parametrize(
    "behaviour, error",
    [
        ({"side_effect": httpx.ReadTimeout("slow")}, AssistantTimeoutException),
        ({"return_value": reply(429, {})}, AssistantUnavailableException),
        ({"return_value": reply(200, {})}, AssistantException),
    ],
)
def test_api_errors(behaviour, error):
    with patch(POST, **behaviour), pytest.raises(error):
        ask()
