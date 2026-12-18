from decimal import Decimal

from app.core.exceptions import BusinessRuleException, NotFoundException


class TransactionNotFoundException(NotFoundException):
    error_code = "TRANSACTION_NOT_FOUND"
    message = "Transaction not found."


class AccountBlockedException(BusinessRuleException):
    error_code = "ACCOUNT_BLOCKED"
    message = "A blocked account cannot send or receive operations."


class SameAccountTransferException(BusinessRuleException):
    error_code = "SAME_ACCOUNT_TRANSFER"
    message = "Source and destination accounts must be different."


class TransferBetweenDifferentOwnersException(BusinessRuleException):
    error_code = "TRANSFER_DIFFERENT_OWNERS"
    message = "Transfers are only allowed between accounts of the same client."


class WithdrawalLimitExceededException(BusinessRuleException):
    error_code = "WITHDRAWAL_LIMIT_EXCEEDED"

    def __init__(self, limit: Decimal) -> None:
        super().__init__(f"Maximum withdrawal per operation is {limit} MAD for this account type.")


class DailyWithdrawalLimitExceededException(BusinessRuleException):
    error_code = "DAILY_WITHDRAWAL_LIMIT_EXCEEDED"

    def __init__(self, limit: Decimal, remaining: Decimal) -> None:
        super().__init__(
            f"Daily withdrawal limit is {limit} MAD for this account type. "
            f"Remaining today: {remaining} MAD."
        )