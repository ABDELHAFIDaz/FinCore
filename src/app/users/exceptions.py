from app.core.exceptions import (
    ConflictException,
    DBMSException,
    ForbiddenException,
    NotFoundException,
)


class UnauthenticatedException(DBMSException):
    status_code = 401
    error_code = "UNAUTHENTICATED"
    message = "Authentication required."


class InsufficientPermissionsException(ForbiddenException):
    error_code = "INSUFFICIENT_PERMISSIONS"
    message = "You are not allowed to perform this action."


class UserBlockedException(ForbiddenException):
    error_code = "USER_BLOCKED"
    message = "This user is blocked."


class UserNotFoundException(NotFoundException):
    error_code = "USER_NOT_FOUND"
    message = "User not found."


class RoleNotFoundException(NotFoundException):
    error_code = "ROLE_NOT_FOUND"
    message = "Role not found."


class EmailAlreadyExistsException(ConflictException):
    error_code = "EMAIL_ALREADY_EXISTS"
    message = "A user with this email already exists."