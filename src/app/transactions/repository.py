from datetime import datetime
from decimal import Decimal
from typing import Literal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.pagination import PaginationParams
from app.transactions.models import Deposit, Transaction, TransactionType, Transfer, Withdrawal

_SORTABLE = {
    "id": Transaction.id,
    "date": Transaction.date,
    "amount": Transaction.amount,
}


class TransactionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, transaction_id: int) -> Transaction | None:
        return self.db.get(Transaction, transaction_id)

    def add(self, transaction: Transaction) -> Transaction:
        self.db.add(transaction)
        self.db.flush()
        return transaction

    def commit(self) -> None:
        self.db.commit()

    def rollback(self) -> None:
        self.db.rollback()

    def withdrawn_between(self, account_id: int, start: datetime, end: datetime) -> Decimal:
        stmt = (
            select(func.coalesce(func.sum(Transaction.amount), 0))
            .join(Withdrawal, Withdrawal.transaction_id == Transaction.id)
            .where(
                Withdrawal.account_id == account_id,
                Transaction.date >= start,
                Transaction.date < end,
            )
        )
        return Decimal(self.db.scalar(stmt))

    def search(
        self,
        *,
        account_ids: list[int] | None,
        type_: TransactionType | None,
        date_from: datetime | None,
        date_to: datetime | None,
        min_amount: Decimal | None,
        max_amount: Decimal | None,
        sort_by: str,
        order: Literal["asc", "desc"],
        params: PaginationParams,
    ) -> tuple[list[Transaction], int]:
        stmt = (
            select(Transaction)
            .outerjoin(Deposit, Deposit.transaction_id == Transaction.id)
            .outerjoin(Withdrawal, Withdrawal.transaction_id == Transaction.id)
            .outerjoin(Transfer, Transfer.transaction_id == Transaction.id)
        )
        if account_ids is not None:
            stmt = stmt.where(
                or_(
                    Deposit.account_id.in_(account_ids),
                    Withdrawal.account_id.in_(account_ids),
                    Transfer.source_account_id.in_(account_ids),
                    Transfer.destination_account_id.in_(account_ids),
                )
            )
        if type_:
            stmt = stmt.where(Transaction.type == type_)
        if date_from:
            stmt = stmt.where(Transaction.date >= date_from)
        if date_to:
            stmt = stmt.where(Transaction.date < date_to)
        if min_amount is not None:
            stmt = stmt.where(Transaction.amount >= min_amount)
        if max_amount is not None:
            stmt = stmt.where(Transaction.amount <= max_amount)

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

        column = _SORTABLE[sort_by]
        stmt = stmt.order_by(column.desc() if order == "desc" else column.asc(), Transaction.id)
        stmt = stmt.offset(params.offset).limit(params.size)
        return list(self.db.scalars(stmt).unique().all()), total