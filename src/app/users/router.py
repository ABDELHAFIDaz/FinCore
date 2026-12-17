from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.core.pagination import Page, PaginationParams
from app.users.dependencies import get_current_user, get_user_service, require_roles
from app.users.models import RoleName, UserStatus
from app.users.schemas import UserCreate, UserResponse, UserUpdate
from app.users.service import UserService

router = APIRouter(prefix="/users", tags=["Users"])

admin_only = Depends(require_roles(RoleName.ADMIN))


@router.get("/me", response_model=UserResponse)
def read_me(current_user: UserResponse = Depends(get_current_user)):
    return current_user


@router.post("", response_model=UserResponse, status_code=201, dependencies=[admin_only])
def create_user(data: UserCreate, service: UserService = Depends(get_user_service)):
    return service.create_user(data)


@router.get("", response_model=Page[UserResponse], dependencies=[admin_only])
def list_users(
    keyword: str | None = Query(None, description="Search in first name, last name, email"),
    role: RoleName | None = None,
    status: UserStatus | None = None,
    sort_by: Literal["id", "first_name", "last_name", "email"] = "id",
    order: Literal["asc", "desc"] = "asc",
    params: PaginationParams = Depends(),
    service: UserService = Depends(get_user_service),
):
    return service.list_users(
        keyword=keyword, role=role, status=status,
        sort_by=sort_by, order=order, params=params,
    )


@router.get("/{user_id}", response_model=UserResponse, dependencies=[admin_only])
def get_user(user_id: int, service: UserService = Depends(get_user_service)):
    return service.get_user(user_id)


@router.patch("/{user_id}", response_model=UserResponse, dependencies=[admin_only])
def update_user(
    user_id: int, data: UserUpdate, service: UserService = Depends(get_user_service)
):
    return service.update_user(user_id, data)


@router.post("/{user_id}/block", response_model=UserResponse, dependencies=[admin_only])
def block_user(user_id: int, service: UserService = Depends(get_user_service)):
    return service.block_user(user_id)


@router.post("/{user_id}/unblock", response_model=UserResponse, dependencies=[admin_only])
def unblock_user(user_id: int, service: UserService = Depends(get_user_service)):
    return service.unblock_user(user_id)