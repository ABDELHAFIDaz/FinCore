from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.assignments.dependencies import get_assignment_service
from app.assignments.schemas import AssignmentRequest, AssignmentResponse
from app.assignments.service import AssignmentService
from app.core.pagination import Page, PaginationParams
from app.users.dependencies import require_roles
from app.users.models import RoleName, UserStatus
from app.users.schemas import UserResponse, UserUpdate

router = APIRouter(
    prefix="/assignments",
    tags=["Assignments"],
    dependencies=[Depends(require_roles(RoleName.ADMIN))],
)

manager_router = APIRouter(prefix="/managers/me/clients", tags=["Manager - My clients"])
manager_only = require_roles(RoleName.MANAGER)


# ---------- Admin ----------
@router.get("", response_model=Page[AssignmentResponse])
def list_assignments(
    manager_id: int | None = None,
    params: PaginationParams = Depends(),
    service: AssignmentService = Depends(get_assignment_service),
):
    return service.list_assignments(manager_id=manager_id, params=params)


@router.get("/{client_id}", response_model=AssignmentResponse)
def get_assignment(client_id: int, service: AssignmentService = Depends(get_assignment_service)):
    return service.get_assignment(client_id)


@router.put("/{client_id}", response_model=AssignmentResponse)
def assign_client(
    client_id: int,
    data: AssignmentRequest,
    service: AssignmentService = Depends(get_assignment_service),
):
    """Assign a client to a manager, or reassign if already assigned."""
    return service.assign_client(client_id, data.manager_id)


# ---------- Manager ----------
@manager_router.get("", response_model=Page[UserResponse])
def list_my_clients(
    keyword: str | None = Query(None, description="Search in first name, last name, email"),
    status: UserStatus | None = None,
    sort_by: Literal["id", "first_name", "last_name", "email"] = "id",
    order: Literal["asc", "desc"] = "asc",
    params: PaginationParams = Depends(),
    current_user: UserResponse = Depends(manager_only),
    service: AssignmentService = Depends(get_assignment_service),
):
    return service.list_my_clients(
        current_user.id, keyword=keyword, status=status,
        sort_by=sort_by, order=order, params=params,
    )


@manager_router.get("/{client_id}", response_model=UserResponse)
def get_my_client(
    client_id: int,
    current_user: UserResponse = Depends(manager_only),
    service: AssignmentService = Depends(get_assignment_service),
):
    return service.get_my_client(current_user.id, client_id)


@manager_router.patch("/{client_id}", response_model=UserResponse)
def update_my_client(
    client_id: int,
    data: UserUpdate,
    current_user: UserResponse = Depends(manager_only),
    service: AssignmentService = Depends(get_assignment_service),
):
    return service.update_my_client(current_user.id, client_id, data)