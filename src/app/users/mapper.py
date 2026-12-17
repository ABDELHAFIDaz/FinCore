from app.users.models import User
from app.users.schemas import UserResponse


def to_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        first_name=user.first_name,
        last_name=user.last_name,
        email=user.email,
        status=user.status,
        role=user.role.name,
    )