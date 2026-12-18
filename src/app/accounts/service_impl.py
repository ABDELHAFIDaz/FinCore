import logging
import secrets
from decimal import Decimal
from typing import Literal

from app.accounts.exceptions import (
    AccountAccessDeniedException,
    AccountAlreadyExistsException,
    AccountNotFoundException,
    InsufficientFundsException,
    OwnerNotClientException,
)
from app.accounts.mapper import to_response
from app.accounts.models import Account, AccountStatus, AccountType
from app.accounts.repository import AccountRepository
from app.accounts.schemas import AccountCreate, AccountResponse
from app.accounts.service import AccountService
from app.assignments.exceptions import ClientNotAssignedException
from app.assignments.service import AssignmentService
from app.core.pagination import Page, PaginationParams
from app.users.exceptions import UserBlockedException
from app.users.models import RoleName, UserStatus
from app.users.schemas import UserResponse
from app.users.service import UserService

logger = logging.getLogger(__name__)


class AccountServiceImpl(AccountService):
    def __init__(
        self,
        repository: AccountRepository,
        user_service: UserService,
        assignment_service: AssignmentService,
    ) -> None:
        self._repo = repository
        self._users = user_service
        self._assignments = assignment_service

    # ---------- helpers ----------
    def _generate_number(self) -> str:
        while True:
            number = f"FB{secrets.randbelow(10**12):012d}"
            if not self._repo.number_exists(number):
                return number

    def _can_access(self, user: UserResponse, account: Account) -> bool:
        if user.role == RoleName.ADMIN:
            return True
        if user.role == RoleName.CLIENT:
            return account.user_id == user.id
        return self._assignments.is_client_assigned_to(account.user_id, user.id)

    def _get_accessible(self, user: UserResponse, account_id: int) -> Account:
        account = self._repo.get_by_id(account_id)
        if account is None:
            raise AccountNotFoundException()
        if not self._can_access(user, account):
            raise AccountAccessDeniedException()
        return account

    # ---------- public API ----------
    def create_account(self, current_user: UserResponse, data: AccountCreate) -> AccountResponse:
        client = self._users.get_user(data.client_id)  # raises UserNotFoundException
        if client.role != RoleName.CLIENT:
            raise OwnerNotClientException()
        if client.status == UserStatus.BLOCKED:
            raise UserBlockedException()
        if not self._assignments.is_client_assigned_to(client.id, current_user.id):
            raise ClientNotAssignedException()
        if self._repo.get_by_owner_and_type(client.id, data.type):
            raise AccountAlreadyExistsException()

        account = Account(
            account_number=self._generate_number(),
            balance=Decimal("0.00"),
            type=data.type,
            user_id=client.id,
        )
        self._repo.add(account)
        self._repo.commit()
        logger.info(
            "Account created: id=%s type=%s owner=%s by manager=%s",
            account.id, account.type.value, client.id, current_user.id,
        )
        return to_response(account)

    def get_account(self, current_user: UserResponse, account_id: int) -> AccountResponse:
        return to_response(self._get_accessible(current_user, account_id))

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
    ) -> Page[AccountResponse]:
        if current_user.role == RoleName.CLIENT:
            owner_ids: list[int] | None = [current_user.id]
        elif current_user.role == RoleName.MANAGER:
            owner_ids = self._assignments.get_client_ids(current_user.id)
        else:
            owner_ids = None  # admin sees everything

        accounts, total = self._repo.search(
            owner_ids=owner_ids, keyword=keyword, type_=type, status=status,
            sort_by=sort_by, order=order, params=params,
        )
        return Page.create([to_response(a) for a in accounts], total, params)

    def block_account(self, current_user: UserResponse, account_id: int) -> AccountResponse:
        return self._set_status(current_user, account_id, AccountStatus.BLOCKED)

    def unblock_account(self, current_user: UserResponse, account_id: int) -> AccountResponse:
        return self._set_status(current_user, account_id, AccountStatus.ACTIVE)

    def _set_status(
        self, current_user: UserResponse, account_id: int, status: AccountStatus
    ) -> AccountResponse:
        account = self._get_accessible(current_user, account_id)
        account.status = status
        self._repo.commit()
        logger.info("Account %s set to %s by user %s", account.id, status.value, current_user.id)
        return to_response(account)

    # ---------- used by the transactions module ----------
    def lock_accounts(self, account_ids: list[int]) -> dict[int, AccountResponse]:
        accounts = self._repo.lock_by_ids(list(set(account_ids)))
        found = {a.id: to_response(a) for a in accounts}
        if len(found) != len(set(account_ids)):
            raise AccountNotFoundException()
        return found

    def apply_delta(self, account_id: int, delta: Decimal) -> AccountResponse:
        account = self._repo.get_by_id(account_id)
        if account is None:
            raise AccountNotFoundException()
        new_balance = account.balance + delta
        if new_balance < 0:
            raise InsufficientFundsException()
        account.balance = new_balance
        self._repo.db.flush()  # no commit: the transactions service commits once
        return to_response(account)

    def get_visible_account_ids(self, current_user: UserResponse) -> list[int] | None:
        if current_user.role == RoleName.ADMIN:
            return None
        if current_user.role == RoleName.CLIENT:
            owner_ids = [current_user.id]
        else:
            owner_ids = self._assignments.get_client_ids(current_user.id)
        return self._repo.list_ids_by_owners(owner_ids)