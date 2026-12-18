from fastapi import Depends
from sqlalchemy.orm import Session

from app.assignments.repository import AssignmentRepository
from app.assignments.service import AssignmentService
from app.assignments.service_impl import AssignmentServiceImpl
from app.core.database import get_db
from app.users.dependencies import get_user_service
from app.users.service import UserService


def get_assignment_repository(db: Session = Depends(get_db)) -> AssignmentRepository:
    return AssignmentRepository(db)


def get_assignment_service(
    repository: AssignmentRepository = Depends(get_assignment_repository),
    user_service: UserService = Depends(get_user_service),
) -> AssignmentService:
    return AssignmentServiceImpl(repository, user_service)