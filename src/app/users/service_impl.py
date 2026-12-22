import logging
from typing import Literal

from app.core.pagination import Page, PaginationParams
from app.core.security import hash_password, verify_password
from app.users.exceptions import (
    EmailAlreadyExistsException,
    RoleNotFoundException,
    UserNotFoundException,
)
from app.users.mapper import to_response
from app.users.models import RoleName, User, UserStatus
from app.users.repository import UserRepository
from app.users.schemas import UserCreate, UserResponse, UserUpdate
from app.users.service import UserService

logger = logging.getLogger(__name__)


class UserServiceImpl(UserService):
    def __init__(self, repository: UserRepository) -> None:
        self._repo = repository

    def _get_or_raise(self, user_id: int) -> User:
        user = self._repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundException()
        return user

    def create_user(self, data: UserCreate) -> UserResponse:
        email = data.email.lower()
        if self._repo.get_by_email(email):
            raise EmailAlreadyExistsException()
        role = self._repo.get_role_by_name(data.role)
        if role is None:
            raise RoleNotFoundException()

        user = User(
            first_name=data.first_name,
            last_name=data.last_name,
            email=email,
            role=role,
            password_hash=hash_password(data.password),
        )
        self._repo.add(user)
        self._repo.commit()
        logger.info("User created: id=%s role=%s", user.id, role.name.value)
        return to_response(user)

    def authenticate(self, email: str, password: str) -> UserResponse | None:
        user = self._repo.get_by_email(email.lower())
        if user is None or user.password_hash is None:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return to_response(user)

    def get_user(self, user_id: int) -> UserResponse:
        return to_response(self._get_or_raise(user_id))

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
    ) -> Page[UserResponse]:
        users, total = self._repo.search(
            keyword=keyword,
            role=role,
            status=status,
            sort_by=sort_by,
            order=order,
            params=params,
            ids=ids,
        )
        return Page.create([to_response(u) for u in users], total, params)

    def update_user(self, user_id: int, data: UserUpdate) -> UserResponse:
        user = self._get_or_raise(user_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)

        new_email = changes.get("email")
        if new_email:
            new_email = new_email.lower()
            existing = self._repo.get_by_email(new_email)
            if existing and existing.id != user.id:
                raise EmailAlreadyExistsException()
            changes["email"] = new_email

        for field, value in changes.items():
            setattr(user, field, value)
        self._repo.commit()
        logger.info("User updated: id=%s fields=%s", user.id, list(changes))
        return to_response(user)

    def block_user(self, user_id: int) -> UserResponse:
        return self._set_status(user_id, UserStatus.BLOCKED)

    def unblock_user(self, user_id: int) -> UserResponse:
        return self._set_status(user_id, UserStatus.ACTIVE)

    def _set_status(self, user_id: int, status: UserStatus) -> UserResponse:
        user = self._get_or_raise(user_id)
        user.status = status
        self._repo.commit()
        logger.info("User status changed: id=%s status=%s", user.id, status.value)
        return to_response(user)