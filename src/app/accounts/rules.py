from dataclasses import dataclass
from decimal import Decimal

from app.accounts.models import AccountType


@dataclass(frozen=True)
class WithdrawalLimits:
    per_operation: Decimal
    per_day: Decimal


# Single source of truth for account-type rules (amounts in MAD). No overdraft.
LIMITS: dict[AccountType, WithdrawalLimits] = {
    AccountType.CHECKING: WithdrawalLimits(Decimal("2000"), Decimal("5000")),
    AccountType.SAVINGS: WithdrawalLimits(Decimal("500"), Decimal("1000")),
}


def get_limits(account_type: AccountType) -> WithdrawalLimits:
    return LIMITS[account_type]