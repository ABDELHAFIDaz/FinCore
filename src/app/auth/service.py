from abc import ABC, abstractmethod

from app.auth.schemas import AccessTokenResponse, TokenPairResponse


class AuthService(ABC):
    @abstractmethod
    def login(self, email: str, password: str) -> TokenPairResponse: ...

    @abstractmethod
    def refresh(self, refresh_token: str) -> AccessTokenResponse: ...
