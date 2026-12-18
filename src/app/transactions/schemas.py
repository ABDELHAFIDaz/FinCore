from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.transactions.models import TransactionType

Amount = Field(gt=0, max_digits=12, decimal_places=2, description="Strictly positive, 2 decimals")


class DepositCreate(BaseModel):
    account_id: int
    amount: Decimal = Amount
    reason: str | None = Field(default=None, max_length=255)


class WithdrawalCreate(BaseModel):
    account_id: int
    amount: Decimal = Amount
    reason: str | None = Field(default=None, max_length=255)


class TransferCreate(BaseModel):
    source_account_id: int
    destination_account_id: int
    amount: Decimal = Amount
    reason: str | None = Field(default=None, max_length=255)


class TransactionResponse(BaseModel):
    id: int
    type: TransactionType
    amount: Decimal
    date: datetime
    reason: str | None
    account_id: int | None = None
    source_account_id: int | None = None
    destination_account_id: int | None = None