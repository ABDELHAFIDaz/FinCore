from typing import Literal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.accounts.models import Account, AccountStatus, AccountType
from app.core.pagination import PaginationParams
from app.users.models import User

_SORTABLE = {
    "id": Account.id,
    "account_number": Account.account_number,
    "balance": Account.balance,
    "opened_at": Account.opened_at,
}


class AccountRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, account_id: int) -> Account | None:
        return self.db.get(Account, account_id)

    def get_by_owner_and_type(self, user_id: int, type_: AccountType) -> Account | None:
        return self.db.scalar(
            select(Account).where(Account.user_id == user_id, Account.type == type_)
        )

    def number_exists(self, number: str) -> bool:
        return self.db.scalar(select(Account.id).where(Account.account_number == number)) is not None

    def add(self, account: Account) -> Account:
        self.db.add(account)
        self.db.flush()
        return account

    def lock_by_ids(self, ids: list[int]) -> list[Account]:
        """SELECT ... FOR UPDATE in a fixed order (by id) to avoid deadlocks."""
        stmt = (
            select(Account)
            .where(Account.id.in_(ids))
            .order_by(Account.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return list(self.db.scalars(stmt).all())

    def commit(self) -> None:
        self.db.commit()

    def search(
        self,
        *,
        owner_ids: list[int] | None,
        keyword: str | None,
        type_: AccountType | None,
        status: AccountStatus | None,
        sort_by: str,
        order: Literal["asc", "desc"],
        params: PaginationParams,
    ) -> tuple[list[Account], int]:
        stmt = select(Account)
        if owner_ids is not None:
            stmt = stmt.where(Account.user_id.in_(owner_ids))
        if keyword:
            pattern = f"%{keyword}%"
            stmt = stmt.join(User, User.id == Account.user_id).where(
                or_(
                    Account.account_number.ilike(pattern),
                    User.first_name.ilike(pattern),
                    User.last_name.ilike(pattern),
                    User.email.ilike(pattern),
                )
            )
        if type_:
            stmt = stmt.where(Account.type == type_)
        if status:
            stmt = stmt.where(Account.status == status)

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

        column = _SORTABLE[sort_by]
        stmt = stmt.order_by(column.desc() if order == "desc" else column.asc(), Account.id)
        stmt = stmt.offset(params.offset).limit(params.size)
        return list(self.db.scalars(stmt).all()), total

    def list_ids_by_owners(self, owner_ids: list[int]) -> list[int]:
        stmt = select(Account.id).where(Account.user_id.in_(owner_ids))
        return list(self.db.scalars(stmt).all())