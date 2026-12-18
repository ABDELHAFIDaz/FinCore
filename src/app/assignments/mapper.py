from app.assignments.models import Assignment
from app.assignments.schemas import AssignmentResponse


def to_response(assignment: Assignment) -> AssignmentResponse:
    return AssignmentResponse(
        id=assignment.id,
        client_id=assignment.client_id,
        manager_id=assignment.manager_id,
        assigned_at=assignment.assigned_at,
    )