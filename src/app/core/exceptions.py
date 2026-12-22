class DBMSException(Exception):
    """Base class for all application exceptions."""

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"
    message: str = "An unexpected error occurred."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.message
        super().__init__(self.message)


class NotFoundException(DBMSException):
    status_code = 404
    error_code = "NOT_FOUND"
    message = "Resource not found."


class ConflictException(DBMSException):
    status_code = 409
    error_code = "CONFLICT"
    message = "Resource conflict."


class BusinessRuleException(DBMSException):
    status_code = 422
    error_code = "BUSINESS_RULE_VIOLATION"
    message = "Business rule violated."


class ForbiddenException(DBMSException):
    status_code = 403
    error_code = "FORBIDDEN"
    message = "Action not allowed."


class UnauthorizedException(DBMSException):
    status_code = 401
    error_code = "UNAUTHENTICATED"
    message = "Authentication required."


class InvalidTokenException(UnauthorizedException):
    error_code = "INVALID_TOKEN"
    message = "Invalid token."


class ExpiredTokenException(UnauthorizedException):
    error_code = "TOKEN_EXPIRED"
    message = "Token has expired."


class InvalidTokenTypeException(UnauthorizedException):
    error_code = "INVALID_TOKEN_TYPE"
    message = "Wrong token type."
