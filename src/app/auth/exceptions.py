from app.core.exceptions import UnauthorizedException


class InvalidCredentialsException(UnauthorizedException):
    error_code = "INVALID_CREDENTIALS"
    message = "Incorrect email or password."
