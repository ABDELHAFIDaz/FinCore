from app.core.exceptions import (
    BusinessRuleException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
)


class AccountNotFoundException(NotFoundException):
    error_code = "ACCOUNT_NOT_FOUND"
    message = "Account not found."


class AccountAccessDeniedException(ForbiddenException):
    error_code = "ACCOUNT_ACCESS_DENIED"
    message = "You do not have access to this account."


class AccountAlreadyExistsException(ConflictException):
    error_code = "ACCOUNT_ALREADY_EXISTS"
    message = "This client already has an account of this type."


class OwnerNotClientException(BusinessRuleException):
    error_code = "OWNER_NOT_CLIENT"
    message = "Only clients can own accounts."


class InsufficientFundsException(BusinessRuleException):
    error_code = "INSUFFICIENT_FUNDS"
    message = "Insufficient balance for this operation."