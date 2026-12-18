from app.accounts.models import Account
from app.accounts.schemas import AccountResponse


def to_response(account: Account) -> AccountResponse:
    return AccountResponse(
        id=account.id,
        account_number=account.account_number,
        balance=account.balance,
        type=account.type,
        status=account.status,
        opened_at=account.opened_at,
        user_id=account.user_id,
    )