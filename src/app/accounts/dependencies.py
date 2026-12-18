from fastapi import Depends
from sqlalchemy.orm import Session

from app.accounts.repository import AccountRepository
from app.accounts.service import AccountService
from app.accounts.service_impl import AccountServiceImpl
from app.assignments.dependencies import get_assignment_service
from app.assignments.service import AssignmentService
from app.core.database import get_db
from app.users.dependencies import get_user_service
from app.users.service import UserService


def get_account_repository(db: Session = Depends(get_db)) -> AccountRepository:
    return AccountRepository(db)


def get_account_service(
    repository: AccountRepository = Depends(get_account_repository),
    user_service: UserService = Depends(get_user_service),
    assignment_service: AssignmentService = Depends(get_assignment_service),
) -> AccountService:
    return AccountServiceImpl(repository, user_service, assignment_service)