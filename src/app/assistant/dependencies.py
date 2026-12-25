from fastapi import Depends

from app.assistant.service import AssistantService
from app.assistant.service_impl import GeminiAssistantService
from app.core.config import Settings, get_settings


def get_assistant_service(settings: Settings = Depends(get_settings)) -> AssistantService:
    return GeminiAssistantService(settings)
