from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.assignments.models import Assignment
from app.core.pagination import PaginationParams


class AssignmentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_client_id(self, client_id: int) -> Assignment | None:
        return self.db.scalar(select(Assignment).where(Assignment.client_id == client_id))

    def add(self, assignment: Assignment) -> Assignment:
        self.db.add(assignment)
        self.db.flush()
        return assignment

    def commit(self) -> None:
        self.db.commit()

    def list_client_ids(self, manager_id: int) -> list[int]:
        stmt = select(Assignment.client_id).where(Assignment.manager_id == manager_id)
        return list(self.db.scalars(stmt).all())

    def search(
        self, *, manager_id: int | None, params: PaginationParams
    ) -> tuple[list[Assignment], int]:
        stmt = select(Assignment)
        if manager_id is not None:
            stmt = stmt.where(Assignment.manager_id == manager_id)
        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        stmt = stmt.order_by(Assignment.id).offset(params.offset).limit(params.size)
        return list(self.db.scalars(stmt).all()), total