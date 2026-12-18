from abc import ABC, abstractmethod
from typing import Literal

from app.assignments.schemas import AssignmentResponse
from app.core.pagination import Page, PaginationParams
from app.users.models import UserStatus
from app.users.schemas import UserResponse, UserUpdate


class AssignmentService(ABC):
    @abstractmethod
    def assign_client(self, client_id: int, manager_id: int) -> AssignmentResponse: ...

    @abstractmethod
    def get_assignment(self, client_id: int) -> AssignmentResponse: ...

    @abstractmethod
    def list_assignments(
        self, *, manager_id: int | None, params: PaginationParams
    ) -> Page[AssignmentResponse]: ...

    @abstractmethod
    def is_client_assigned_to(self, client_id: int, manager_id: int) -> bool: ...

    @abstractmethod
    def list_my_clients(
        self,
        manager_id: int,
        *,
        keyword: str | None,
        status: UserStatus | None,
        sort_by: str,
        order: Literal["asc", "desc"],
        params: PaginationParams,
    ) -> Page[UserResponse]: ...

    @abstractmethod
    def get_my_client(self, manager_id: int, client_id: int) -> UserResponse: ...

    @abstractmethod
    def update_my_client(
        self, manager_id: int, client_id: int, data: UserUpdate
    ) -> UserResponse: ...

    @abstractmethod
    def get_client_ids(self, manager_id: int) -> list[int]: ...