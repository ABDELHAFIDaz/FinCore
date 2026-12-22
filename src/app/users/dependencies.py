from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import UnauthorizedException
from app.core.security import TokenType, decode_token
from app.users.exceptions import (
    InsufficientPermissionsException,
    UserBlockedException,
    UserNotFoundException,
)
from app.users.models import RoleName, UserStatus
from app.users.repository import UserRepository
from app.users.schemas import UserResponse
from app.users.service import UserService
from app.users.service_impl import UserServiceImpl

bearer = HTTPBearer(auto_error=False)


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


def get_user_service(
    repository: UserRepository = Depends(get_user_repository),
) -> UserService:
    return UserServiceImpl(repository)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    if credentials is None:
        raise UnauthorizedException("Missing access token.")
    user_id = decode_token(credentials.credentials, TokenType.ACCESS)
    try:
        user = service.get_user(user_id)
    except UserNotFoundException:
        raise UnauthorizedException("Unknown user.")
    if user.status == UserStatus.BLOCKED:
        raise UserBlockedException()
    return user


def require_roles(*roles: RoleName):
    def checker(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
        if current_user.role not in roles:
            raise InsufficientPermissionsException()
        return current_user

    return checker