from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.core.pagination import Page, PaginationParams
from app.transactions.dependencies import get_transaction_service
from app.transactions.models import TransactionType
from app.transactions.schemas import (
    DepositCreate,
    TransactionResponse,
    TransferCreate,
    WithdrawalCreate,
)
from app.transactions.service import TransactionService
from app.users.dependencies import get_current_user, require_roles
from app.users.models import RoleName
from app.users.schemas import UserResponse

router = APIRouter(prefix="/transactions", tags=["Transactions"])
client_only = require_roles(RoleName.CLIENT)


@router.post("/deposits", response_model=TransactionResponse, status_code=201)
def create_deposit(
    data: DepositCreate,
    current_user: UserResponse = Depends(client_only),
    service: TransactionService = Depends(get_transaction_service),
):
    return service.deposit(current_user, data)


@router.post("/withdrawals", response_model=TransactionResponse, status_code=201)
def create_withdrawal(
    data: WithdrawalCreate,
    current_user: UserResponse = Depends(client_only),
    service: TransactionService = Depends(get_transaction_service),
):
    return service.withdraw(current_user, data)


@router.post("/transfers", response_model=TransactionResponse, status_code=201)
def create_transfer(
    data: TransferCreate,
    current_user: UserResponse = Depends(client_only),
    service: TransactionService = Depends(get_transaction_service),
):
    """Transfer between two accounts of the same client (checking <-> savings)."""
    return service.transfer(current_user, data)


@router.get("", response_model=Page[TransactionResponse])
def list_transactions(
    account_id: int | None = Query(None, description="History of one account"),
    type: TransactionType | None = None,
    date_from: date | None = Query(None, description="YYYY-MM-DD, inclusive"),
    date_to: date | None = Query(None, description="YYYY-MM-DD, inclusive"),
    min_amount: Decimal | None = Query(None, ge=0),
    max_amount: Decimal | None = Query(None, ge=0),
    sort_by: Literal["id", "date", "amount"] = "date",
    order: Literal["asc", "desc"] = "desc",
    params: PaginationParams = Depends(),
    current_user: UserResponse = Depends(get_current_user),
    service: TransactionService = Depends(get_transaction_service),
):
    """Client: own history. Manager: assigned clients. Admin: everything."""
    return service.list_transactions(
        current_user, account_id=account_id, type=type, date_from=date_from,
        date_to=date_to, min_amount=min_amount, max_amount=max_amount,
        sort_by=sort_by, order=order, params=params,
    )


@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: int,
    current_user: UserResponse = Depends(get_current_user),
    service: TransactionService = Depends(get_transaction_service),
):
    return service.get_transaction(current_user, transaction_id)