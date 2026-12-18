from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Literal

from app.accounts.models import AccountStatus, AccountType
from app.accounts.schemas import AccountCreate, AccountResponse
from app.core.pagination import Page, PaginationParams
from app.users.schemas import UserResponse


class AccountService(ABC):
    @abstractmethod
    def create_account(self, current_user: UserResponse, data: AccountCreate) -> AccountResponse: ...

    @abstractmethod
    def get_account(self, current_user: UserResponse, account_id: int) -> AccountResponse: ...

    @abstractmethod
    def list_accounts(
        self,
        current_user: UserResponse,
        *,
        keyword: str | None,
        type: AccountType | None,
        status: AccountStatus | None,
        sort_by: str,
        order: Literal["asc", "desc"],
        params: PaginationParams,
    ) -> Page[AccountResponse]: ...

    @abstractmethod
    def block_account(self, current_user: UserResponse, account_id: int) -> AccountResponse: ...

    @abstractmethod
    def unblock_account(self, current_user: UserResponse, account_id: int) -> AccountResponse: ...

    # --- Used only by the transactions module (no commit: the caller owns the transaction) ---
    @abstractmethod
    def lock_accounts(self, account_ids: list[int]) -> dict[int, AccountResponse]: ...

    @abstractmethod
    def apply_delta(self, account_id: int, delta: Decimal) -> AccountResponse: ...

    @abstractmethod
    def get_visible_account_ids(self, current_user: UserResponse) -> list[int] | None:
        """None means 'all accounts' (admin)."""