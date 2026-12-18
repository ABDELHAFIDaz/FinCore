from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.accounts.dependencies import get_account_service
from app.accounts.models import AccountStatus, AccountType
from app.accounts.schemas import AccountCreate, AccountResponse
from app.accounts.service import AccountService
from app.core.pagination import Page, PaginationParams
from app.users.dependencies import get_current_user, require_roles
from app.users.models import RoleName
from app.users.schemas import UserResponse

router = APIRouter(prefix="/accounts", tags=["Accounts"])
manager_only = require_roles(RoleName.MANAGER)


@router.post("", response_model=AccountResponse, status_code=201)
def create_account(
    data: AccountCreate,
    current_user: UserResponse = Depends(manager_only),
    service: AccountService = Depends(get_account_service),
):
    """A manager opens a checking or savings account for one of their clients."""
    return service.create_account(current_user, data)


@router.get("", response_model=Page[AccountResponse])
def list_accounts(
    keyword: str | None = Query(None, description="Account number, owner name or email"),
    type: AccountType | None = None,
    status: AccountStatus | None = None,
    sort_by: Literal["id", "account_number", "balance", "opened_at"] = "id",
    order: Literal["asc", "desc"] = "asc",
    params: PaginationParams = Depends(),
    current_user: UserResponse = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
):
    """Client: own accounts. Manager: accounts of assigned clients. Admin: all."""
    return service.list_accounts(
        current_user, keyword=keyword, type=type, status=status,
        sort_by=sort_by, order=order, params=params,
    )


@router.get("/{account_id}", response_model=AccountResponse)
def get_account(
    account_id: int,
    current_user: UserResponse = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
):
    return service.get_account(current_user, account_id)


@router.post("/{account_id}/block", response_model=AccountResponse)
def block_account(
    account_id: int,
    current_user: UserResponse = Depends(manager_only),
    service: AccountService = Depends(get_account_service),
):
    return service.block_account(current_user, account_id)


@router.post("/{account_id}/unblock", response_model=AccountResponse)
def unblock_account(
    account_id: int,
    current_user: UserResponse = Depends(manager_only),
    service: AccountService = Depends(get_account_service),
):
    return service.unblock_account(current_user, account_id)