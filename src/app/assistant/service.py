from abc import ABC, abstractmethod


class AssistantService(ABC):
    @abstractmethod
    def ask(self, question: str) -> str: ...
