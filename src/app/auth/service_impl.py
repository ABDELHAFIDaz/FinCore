import logging

from app.auth.exceptions import InvalidCredentialsException
from app.auth.schemas import AccessTokenResponse, TokenPairResponse
from app.auth.service import AuthService
from app.core.exceptions import UnauthorizedException
from app.core.security import TokenType, create_token, decode_token
from app.users.exceptions import UserBlockedException, UserNotFoundException
from app.users.models import UserStatus
from app.users.service import UserService

logger = logging.getLogger(__name__)


class AuthServiceImpl(AuthService):
    def __init__(self, user_service: UserService) -> None:
        self._users = user_service

    def login(self, email: str, password: str) -> TokenPairResponse:
        user = self._users.authenticate(email, password)
        if user is None:
            raise InvalidCredentialsException()
        if user.status == UserStatus.BLOCKED:
            raise UserBlockedException()
        logger.info("User logged in: id=%s", user.id)
        return TokenPairResponse(
            access_token=create_token(user.id, TokenType.ACCESS),
            refresh_token=create_token(user.id, TokenType.REFRESH),
        )

    def refresh(self, refresh_token: str) -> AccessTokenResponse:
        user_id = decode_token(refresh_token, TokenType.REFRESH)
        try:
            user = self._users.get_user(user_id)
        except UserNotFoundException:
            raise UnauthorizedException("Unknown user.")
        if user.status == UserStatus.BLOCKED:
            raise UserBlockedException()
        return AccessTokenResponse(access_token=create_token(user.id, TokenType.ACCESS))
