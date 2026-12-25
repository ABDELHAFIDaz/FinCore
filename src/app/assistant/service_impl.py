import logging

import httpx

from app.assistant.exceptions import (
    AssistantException,
    AssistantTimeoutException,
    AssistantUnavailableException,
)
from app.assistant.prompt import SYSTEM_PROMPT
from app.assistant.service import AssistantService
from app.core.config import Settings

logger = logging.getLogger(__name__)

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiAssistantService(AssistantService):
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def ask(self, question: str) -> str:
        s = self._settings
        if not s.gemini_api_key:
            logger.error("GEMINI_API_KEY is not set")
            raise AssistantUnavailableException()

        body = {
            "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": [{"role": "user", "parts": [{"text": question}]}],
            "generationConfig": {
                "temperature": s.llm_temperature,
                "topP": s.llm_top_p,
                "maxOutputTokens": s.llm_max_output_tokens,
            },
        }
        try:
            response = httpx.post(
                API_URL.format(model=s.gemini_model),
                headers={"x-goog-api-key": s.gemini_api_key},
                json=body,
                timeout=s.llm_timeout_seconds,
            )
            response.raise_for_status()
            parts = response.json()["candidates"][0]["content"]["parts"]
            answer = "".join(part.get("text", "") for part in parts).strip()
        except httpx.TimeoutException:
            logger.warning("LLM request timed out")
            raise AssistantTimeoutException()
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            logger.error("LLM API returned %s: %s", status, exc.response.text[:500])
            if status == 429 or status >= 500:
                raise AssistantUnavailableException()
            raise AssistantException()
        except httpx.RequestError as exc:
            logger.error("LLM API unreachable: %s", exc)
            raise AssistantUnavailableException()
        except (KeyError, IndexError, TypeError, ValueError):
            logger.error("Unexpected LLM response format")
            raise AssistantException()

        if not answer:
            raise AssistantException()
        return answer
