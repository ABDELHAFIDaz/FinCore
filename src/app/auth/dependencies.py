from fastapi import Depends

from app.auth.service import AuthService
from app.auth.service_impl import AuthServiceImpl
from app.users.dependencies import get_user_service
from app.users.service import UserService


def get_auth_service(user_service: UserService = Depends(get_user_service)) -> AuthService:
    return AuthServiceImpl(user_service)
