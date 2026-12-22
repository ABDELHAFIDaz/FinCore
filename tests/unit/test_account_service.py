from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import create_autospec

import pytest

from app.accounts.exceptions import (
    AccountAccessDeniedException,
    AccountAlreadyExistsException,
    InsufficientFundsException,
    OwnerNotClientException,
)
from app.accounts.models import Account, AccountStatus, AccountType
from app.accounts.repository import AccountRepository
from app.accounts.schemas import AccountCreate
from app.accounts.service_impl import AccountServiceImpl
from app.assignments.exceptions import ClientNotAssignedException
from app.assignments.service import AssignmentService
from app.users.models import RoleName, UserStatus
from app.users.schemas import UserResponse
from app.users.service import UserService


def user(user_id, role):
    return UserResponse(
        id=user_id, first_name="A", last_name="B", email="a@test.com",
        status=UserStatus.ACTIVE, role=role,
    )


MANAGER = user(2, RoleName.MANAGER)
NEW_ACCOUNT = AccountCreate(client_id=1, type=AccountType.CHECKING)


def save(account):
    """What the database would fill in."""
    account.id, account.status = 10, AccountStatus.ACTIVE
    account.opened_at = datetime.now(timezone.utc)
    return account


@pytest.fixture
def repo():
    mock = create_autospec(AccountRepository, instance=True)
    mock.add.side_effect = save
    mock.number_exists.return_value = False
    mock.get_by_owner_and_type.return_value = None
    return mock


@pytest.fixture
def users():
    mock = create_autospec(UserService, instance=True)
    mock.get_user.return_value = user(1, RoleName.CLIENT)
    return mock


@pytest.fixture
def assignments():
    mock = create_autospec(AssignmentService, instance=True)
    mock.is_client_assigned_to.return_value = True
    return mock


@pytest.fixture
def service(repo, users, assignments):
    return AccountServiceImpl(repo, users, assignments)


def test_create_account_success(service, repo):
    result = service.create_account(MANAGER, NEW_ACCOUNT)

    assert result.balance == Decimal("0")
    assert result.user_id == 1
    repo.commit.assert_called_once()


def test_only_clients_own_accounts(service, users):
    users.get_user.return_value = user(3, RoleName.MANAGER)

    with pytest.raises(OwnerNotClientException):
        service.create_account(MANAGER, NEW_ACCOUNT)


def test_client_must_be_assigned(service, assignments):
    assignments.is_client_assigned_to.return_value = False

    with pytest.raises(ClientNotAssignedException):
        service.create_account(MANAGER, NEW_ACCOUNT)


def test_one_account_per_type(service, repo):
    repo.get_by_owner_and_type.return_value = Account()

    with pytest.raises(AccountAlreadyExistsException):
        service.create_account(MANAGER, NEW_ACCOUNT)


def test_client_cannot_read_another_account(service, repo):
    repo.get_by_id.return_value = Account(id=10, user_id=99)

    with pytest.raises(AccountAccessDeniedException):
        service.get_account(user(1, RoleName.CLIENT), 10)


def test_balance_never_negative(service, repo):
    repo.get_by_id.return_value = Account(id=10, balance=Decimal("50"))

    with pytest.raises(InsufficientFundsException):
        service.apply_delta(10, Decimal("-51"))
