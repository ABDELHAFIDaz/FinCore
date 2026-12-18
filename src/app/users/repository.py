from typing import Literal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.pagination import PaginationParams
from app.users.models import Role, RoleName, User, UserStatus

_SORTABLE = {
    "id": User.id,
    "first_name": User.first_name,
    "last_name": User.last_name,
    "email": User.email,
}


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

    def get_role_by_name(self, name: RoleName) -> Role | None:
        return self.db.scalar(select(Role).where(Role.name == name))

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user

    def commit(self) -> None:
        self.db.commit()

    def search(
        self,
        *,
        keyword: str | None,
        role: RoleName | None,
        status: UserStatus | None,
        sort_by: str,
        order: Literal["asc", "desc"],
        params: PaginationParams,
        ids: list[int] | None = None,
    ) -> tuple[list[User], int]:
        stmt = select(User)
        if ids is not None:
            stmt = stmt.where(User.id.in_(ids))
        if keyword:
            pattern = f"%{keyword}%"
            stmt = stmt.where(
                or_(
                    User.first_name.ilike(pattern),
                    User.last_name.ilike(pattern),
                    User.email.ilike(pattern),
                )
            )
        if role:
            stmt = stmt.join(Role, User.role_id == Role.id).where(Role.name == role)
        if status:
            stmt = stmt.where(User.status == status)

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

        column = _SORTABLE[sort_by]
        stmt = stmt.order_by(column.desc() if order == "desc" else column.asc(), User.id)
        stmt = stmt.offset(params.offset).limit(params.size)
        return list(self.db.scalars(stmt).unique().all()), total