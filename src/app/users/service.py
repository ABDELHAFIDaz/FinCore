from abc import ABC, abstractmethod
from typing import Literal

from app.core.pagination import Page, PaginationParams
from app.users.models import RoleName, UserStatus
from app.users.schemas import UserCreate, UserResponse, UserUpdate


class UserService(ABC):
    @abstractmethod
    def create_user(self, data: UserCreate) -> UserResponse: ...

    @abstractmethod
    def authenticate(self, email: str, password: str) -> UserResponse | None:
        """Return the user if the email and password match, else None."""

    @abstractmethod
    def get_user(self, user_id: int) -> UserResponse: ...

    @abstractmethod
    def list_users(
        self,
        *,
        keyword: str | None,
        role: RoleName | None,
        status: UserStatus | None,
        sort_by: str,
        order: Literal["asc", "desc"],
        params: PaginationParams,
        ids: list[int] | None = None,
    ) -> Page[UserResponse]: ...

    @abstractmethod
    def update_user(self, user_id: int, data: UserUpdate) -> UserResponse: ...

    @abstractmethod
    def block_user(self, user_id: int) -> UserResponse: ...

    @abstractmethod
    def unblock_user(self, user_id: int) -> UserResponse: ...