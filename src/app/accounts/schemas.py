from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.accounts.models import AccountStatus, AccountType


class AccountCreate(BaseModel):
    client_id: int
    type: AccountType


class AccountResponse(BaseModel):
    id: int
    account_number: str
    balance: Decimal
    type: AccountType
    status: AccountStatus
    opened_at: datetime
    user_id: int