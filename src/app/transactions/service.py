from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal
from typing import Literal

from app.core.pagination import Page, PaginationParams
from app.transactions.models import TransactionType
from app.transactions.schemas import (
    DepositCreate,
    TransactionResponse,
    TransferCreate,
    WithdrawalCreate,
)
from app.users.schemas import UserResponse


class TransactionService(ABC):
    @abstractmethod
    def deposit(self, current_user: UserResponse, data: DepositCreate) -> TransactionResponse: ...

    @abstractmethod
    def withdraw(self, current_user: UserResponse, data: WithdrawalCreate) -> TransactionResponse: ...

    @abstractmethod
    def transfer(self, current_user: UserResponse, data: TransferCreate) -> TransactionResponse: ...

    @abstractmethod
    def get_transaction(self, current_user: UserResponse, transaction_id: int) -> TransactionResponse: ...

    @abstractmethod
    def list_transactions(
        self,
        current_user: UserResponse,
        *,
        account_id: int | None,
        type: TransactionType | None,
        date_from: date | None,
        date_to: date | None,
        min_amount: Decimal | None,
        max_amount: Decimal | None,
        sort_by: str,
        order: Literal["asc", "desc"],
        params: PaginationParams,
    ) -> Page[TransactionResponse]: ...