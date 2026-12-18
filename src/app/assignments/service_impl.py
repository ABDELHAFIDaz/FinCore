import logging
from datetime import datetime, timezone
from typing import Literal

from app.assignments.exceptions import (
    AssignmentNotFoundException,
    ClientNotAssignedException,
    ManagerBlockedException,
    NotAClientException,
    NotAManagerException,
)
from app.assignments.mapper import to_response
from app.assignments.models import Assignment
from app.assignments.repository import AssignmentRepository
from app.assignments.schemas import AssignmentResponse
from app.assignments.service import AssignmentService
from app.core.pagination import Page, PaginationParams
from app.users.models import RoleName, UserStatus
from app.users.schemas import UserResponse, UserUpdate
from app.users.service import UserService

logger = logging.getLogger(__name__)


class AssignmentServiceImpl(AssignmentService):
    def __init__(self, repository: AssignmentRepository, user_service: UserService) -> None:
        self._repo = repository
        self._users = user_service

    def assign_client(self, client_id: int, manager_id: int) -> AssignmentResponse:
        client = self._users.get_user(client_id)  # raises UserNotFoundException
        if client.role != RoleName.CLIENT:
            raise NotAClientException()
        manager = self._users.get_user(manager_id)
        if manager.role != RoleName.MANAGER:
            raise NotAManagerException()
        if manager.status == UserStatus.BLOCKED:
            raise ManagerBlockedException()

        assignment = self._repo.get_by_client_id(client_id)
        if assignment:
            assignment.manager_id = manager_id
            assignment.assigned_at = datetime.now(timezone.utc)
        else:
            assignment = self._repo.add(Assignment(client_id=client_id, manager_id=manager_id))
        self._repo.commit()
        logger.info("Client %s assigned to manager %s", client_id, manager_id)
        return to_response(assignment)

    def get_assignment(self, client_id: int) -> AssignmentResponse:
        assignment = self._repo.get_by_client_id(client_id)
        if assignment is None:
            raise AssignmentNotFoundException()
        return to_response(assignment)

    def list_assignments(
        self, *, manager_id: int | None, params: PaginationParams
    ) -> Page[AssignmentResponse]:
        items, total = self._repo.search(manager_id=manager_id, params=params)
        return Page.create([to_response(a) for a in items], total, params)

    def is_client_assigned_to(self, client_id: int, manager_id: int) -> bool:
        assignment = self._repo.get_by_client_id(client_id)
        return assignment is not None and assignment.manager_id == manager_id

    def _ensure_assigned(self, manager_id: int, client_id: int) -> None:
        if not self.is_client_assigned_to(client_id, manager_id):
            raise ClientNotAssignedException()

    def list_my_clients(
        self,
        manager_id: int,
        *,
        keyword: str | None,
        status: UserStatus | None,
        sort_by: str,
        order: Literal["asc", "desc"],
        params: PaginationParams,
    ) -> Page[UserResponse]:
        return self._users.list_users(
            keyword=keyword,
            role=RoleName.CLIENT,
            status=status,
            sort_by=sort_by,
            order=order,
            params=params,
            ids=self._repo.list_client_ids(manager_id),
        )

    def get_my_client(self, manager_id: int, client_id: int) -> UserResponse:
        self._ensure_assigned(manager_id, client_id)
        return self._users.get_user(client_id)

    def update_my_client(
        self, manager_id: int, client_id: int, data: UserUpdate
    ) -> UserResponse:
        self._ensure_assigned(manager_id, client_id)
        return self._users.update_user(client_id, data)

    def get_client_ids(self, manager_id: int) -> list[int]:
        return self._repo.list_client_ids(manager_id)