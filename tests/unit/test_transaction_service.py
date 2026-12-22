from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import create_autospec

import pytest

from app.accounts.exceptions import AccountAccessDeniedException, InsufficientFundsException
from app.accounts.models import AccountStatus, AccountType
from app.accounts.schemas import AccountResponse
from app.accounts.service import AccountService
from app.transactions.exceptions import (
    AccountBlockedException,
    DailyWithdrawalLimitExceededException,
    SameAccountTransferException,
    WithdrawalLimitExceededException,
)
from app.transactions.repository import TransactionRepository
from app.transactions.schemas import DepositCreate, TransferCreate, WithdrawalCreate
from app.transactions.service_impl import TransactionServiceImpl
from app.users.models import RoleName, UserStatus
from app.users.schemas import UserResponse

CLIENT = UserResponse(
    id=1, first_name="A", last_name="B", email="a@test.com",
    status=UserStatus.ACTIVE, role=RoleName.CLIENT,
)


def account(user_id=1, status=AccountStatus.ACTIVE, account_id=10):
    return AccountResponse(
        id=account_id, account_number="FB000000000010", balance=Decimal("10000"),
        type=AccountType.CHECKING, status=status,
        opened_at=datetime.now(timezone.utc), user_id=user_id,
    )


def save(tx):
    """What the database would fill in."""
    tx.id, tx.date = 1, datetime.now(timezone.utc)
    return tx


@pytest.fixture
def repo():
    mock = create_autospec(TransactionRepository, instance=True)
    mock.add.side_effect = save
    mock.withdrawn_between.return_value = Decimal("0")
    return mock


@pytest.fixture
def accounts():
    mock = create_autospec(AccountService, instance=True)
    mock.lock_accounts.return_value = {10: account()}
    return mock


@pytest.fixture
def service(repo, accounts):
    return TransactionServiceImpl(repo, accounts)


def withdrawal(amount):
    return WithdrawalCreate(account_id=10, amount=Decimal(amount))


def test_deposit_success(service, repo, accounts):
    result = service.deposit(CLIENT, DepositCreate(account_id=10, amount=Decimal("100")))

    assert result.amount == Decimal("100")
    accounts.apply_delta.assert_called_once_with(10, Decimal("100"))
    repo.commit.assert_called_once()


def test_withdrawal_success(service, accounts):
    service.withdraw(CLIENT, withdrawal("2000"))

    accounts.apply_delta.assert_called_once_with(10, Decimal("-2000"))


@pytest.mark.parametrize(
    "amount, already_withdrawn, error",
    [
        ("2001", "0", WithdrawalLimitExceededException),
        ("2000", "4000", DailyWithdrawalLimitExceededException),
    ],
)
def test_withdrawal_limits(service, repo, accounts, amount, already_withdrawn, error):
    repo.withdrawn_between.return_value = Decimal(already_withdrawn)

    with pytest.raises(error):
        service.withdraw(CLIENT, withdrawal(amount))

    accounts.apply_delta.assert_not_called()
    repo.rollback.assert_called_once()


@pytest.mark.parametrize(
    "found, error",
    [
        (account(user_id=2), AccountAccessDeniedException),
        (account(status=AccountStatus.BLOCKED), AccountBlockedException),
    ],
)
def test_withdrawal_refused(service, repo, accounts, found, error):
    accounts.lock_accounts.return_value = {10: found}

    with pytest.raises(error):
        service.withdraw(CLIENT, withdrawal("10"))

    repo.commit.assert_not_called()


def test_insufficient_funds_rolls_back(service, repo, accounts):
    accounts.apply_delta.side_effect = InsufficientFundsException()

    with pytest.raises(InsufficientFundsException):
        service.withdraw(CLIENT, withdrawal("10"))

    repo.rollback.assert_called_once()
    repo.commit.assert_not_called()


def test_transfer_to_same_account(service):
    data = TransferCreate(source_account_id=10, destination_account_id=10, amount=Decimal("1"))

    with pytest.raises(SameAccountTransferException):
        service.transfer(CLIENT, data)


def test_transfer_success(service, repo, accounts):
    accounts.lock_accounts.return_value = {10: account(), 11: account(account_id=11)}
    data = TransferCreate(source_account_id=10, destination_account_id=11, amount=Decimal("50"))

    result = service.transfer(CLIENT, data)

    assert result.destination_account_id == 11
    assert accounts.apply_delta.call_count == 2
    repo.commit.assert_called_once()
