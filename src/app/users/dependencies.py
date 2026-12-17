from fastapi import Depends
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.users.exceptions import (
    InsufficientPermissionsException,
    UnauthenticatedException,
    UserBlockedException,
    UserNotFoundException,
)
from app.users.models import RoleName, UserStatus
from app.users.repository import UserRepository
from app.users.schemas import UserResponse
from app.users.service import UserService
from app.users.service_impl import UserServiceImpl

user_id_header = APIKeyHeader(name="X-User-Id", auto_error=False)


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


def get_user_service(
    repository: UserRepository = Depends(get_user_repository),
) -> UserService:
    return UserServiceImpl(repository)


def get_current_user(
    x_user_id: str | None = Depends(user_id_header),
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    if x_user_id is None:
        raise UnauthenticatedException("Missing X-User-Id header.")
    try:
        user = service.get_user(int(x_user_id))
    except (ValueError, UserNotFoundException):
        raise UnauthenticatedException("Unknown user.")
    if user.status == UserStatus.BLOCKED:
        raise UserBlockedException()
    return user


def require_roles(*roles: RoleName):
    def checker(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
        if current_user.role not in roles:
            raise InsufficientPermissionsException()
        return current_user

    return checker