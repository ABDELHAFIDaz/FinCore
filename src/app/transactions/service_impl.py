import logging
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Callable, Literal

from app.accounts.exceptions import AccountAccessDeniedException
from app.accounts.models import AccountStatus
from app.accounts.rules import get_limits
from app.accounts.schemas import AccountResponse
from app.accounts.service import AccountService
from app.core.pagination import Page, PaginationParams
from app.transactions.exceptions import (
    AccountBlockedException,
    DailyWithdrawalLimitExceededException,
    SameAccountTransferException,
    TransactionNotFoundException,
    TransferBetweenDifferentOwnersException,
    WithdrawalLimitExceededException,
)
from app.transactions.mapper import to_response
from app.transactions.models import Deposit, Transaction, TransactionType, Transfer, Withdrawal
from app.transactions.repository import TransactionRepository
from app.transactions.schemas import (
    DepositCreate,
    TransactionResponse,
    TransferCreate,
    WithdrawalCreate,
)
from app.transactions.service import TransactionService
from app.users.schemas import UserResponse

logger = logging.getLogger(__name__)


def _involved_account_ids(tx: Transaction) -> set[int]:
    if tx.deposit:
        return {tx.deposit.account_id}
    if tx.withdrawal:
        return {tx.withdrawal.account_id}
    if tx.transfer:
        return {tx.transfer.source_account_id, tx.transfer.destination_account_id}
    return set()


class TransactionServiceImpl(TransactionService):
    def __init__(self, repository: TransactionRepository, account_service: AccountService) -> None:
        self._repo = repository
        self._accounts = account_service

    # ---------- helpers ----------
    def _atomic(self, operation: Callable[[], Transaction]) -> TransactionResponse:
        """All-or-nothing: one commit on success, full rollback on any failure."""
        try:
            tx = operation()
            self._repo.commit()
        except Exception:
            self._repo.rollback()
            raise
        return to_response(tx)

    @staticmethod
    def _check_owner(user: UserResponse, account: AccountResponse) -> None:
        if account.user_id != user.id:
            raise AccountAccessDeniedException()

    @staticmethod
    def _check_active(account: AccountResponse) -> None:
        if account.status == AccountStatus.BLOCKED:
            raise AccountBlockedException()

    # ---------- write operations ----------
    def deposit(self, current_user: UserResponse, data: DepositCreate) -> TransactionResponse:
        def operation() -> Transaction:
            account = self._accounts.lock_accounts([data.account_id])[data.account_id]
            self._check_owner(current_user, account)
            self._check_active(account)

            self._accounts.apply_delta(account.id, data.amount)
            tx = Transaction(
                type=TransactionType.DEPOSIT,
                amount=data.amount,
                reason=data.reason,
                deposit=Deposit(account_id=account.id),
            )
            return self._repo.add(tx)

        result = self._atomic(operation)
        logger.info("Deposit %s: %s MAD on account %s by user %s",
                    result.id, data.amount, data.account_id, current_user.id)
        return result

    def withdraw(self, current_user: UserResponse, data: WithdrawalCreate) -> TransactionResponse:
        def operation() -> Transaction:
            account = self._accounts.lock_accounts([data.account_id])[data.account_id]
            self._check_owner(current_user, account)
            self._check_active(account)

            limits = get_limits(account.type)
            if data.amount > limits.per_operation:
                raise WithdrawalLimitExceededException(limits.per_operation)

            now = datetime.now(timezone.utc)
            day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            already = self._repo.withdrawn_between(
                account.id, day_start, day_start + timedelta(days=1)
            )
            if already + data.amount > limits.per_day:
                raise DailyWithdrawalLimitExceededException(
                    limits.per_day, max(limits.per_day - already, Decimal("0"))
                )

            self._accounts.apply_delta(account.id, -data.amount)  # raises if balance too low
            tx = Transaction(
                type=TransactionType.WITHDRAWAL,
                amount=data.amount,
                reason=data.reason,
                withdrawal=Withdrawal(account_id=account.id),
            )
            return self._repo.add(tx)

        result = self._atomic(operation)
        logger.info("Withdrawal %s: %s MAD from account %s by user %s",
                    result.id, data.amount, data.account_id, current_user.id)
        return result

    def transfer(self, current_user: UserResponse, data: TransferCreate) -> TransactionResponse:
        if data.source_account_id == data.destination_account_id:
            raise SameAccountTransferException()

        def operation() -> Transaction:
            accounts = self._accounts.lock_accounts(
                [data.source_account_id, data.destination_account_id]
            )
            source = accounts[data.source_account_id]
            destination = accounts[data.destination_account_id]

            self._check_owner(current_user, source)
            if destination.user_id != source.user_id:
                raise TransferBetweenDifferentOwnersException()
            self._check_active(source)
            self._check_active(destination)

            self._accounts.apply_delta(source.id, -data.amount)  # raises if balance too low
            self._accounts.apply_delta(destination.id, data.amount)
            tx = Transaction(
                type=TransactionType.TRANSFER,
                amount=data.amount,
                reason=data.reason,
                transfer=Transfer(
                    source_account_id=source.id, destination_account_id=destination.id
                ),
            )
            return self._repo.add(tx)

        result = self._atomic(operation)
        logger.info("Transfer %s: %s MAD from account %s to %s by user %s",
                    result.id, data.amount, data.source_account_id,
                    data.destination_account_id, current_user.id)
        return result

    # ---------- read operations ----------
    def get_transaction(self, current_user: UserResponse, transaction_id: int) -> TransactionResponse:
        tx = self._repo.get_by_id(transaction_id)
        if tx is None:
            raise TransactionNotFoundException()
        visible = self._accounts.get_visible_account_ids(current_user)
        if visible is not None and not (_involved_account_ids(tx) & set(visible)):
            raise TransactionNotFoundException()  # 404 so we don't reveal it exists
        return to_response(tx)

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
    ) -> Page[TransactionResponse]:
        if account_id is not None:
            self._accounts.get_account(current_user, account_id)  # 404 / 403 if not allowed
            scope: list[int] | None = [account_id]
        else:
            scope = self._accounts.get_visible_account_ids(current_user)

        start = datetime.combine(date_from, time.min, tzinfo=timezone.utc) if date_from else None
        end = (
            datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=timezone.utc)
            if date_to
            else None
        )

        items, total = self._repo.search(
            account_ids=scope, type_=type, date_from=start, date_to=end,
            min_amount=min_amount, max_amount=max_amount,
            sort_by=sort_by, order=order, params=params,
        )
        return Page.create([to_response(t) for t in items], total, params)