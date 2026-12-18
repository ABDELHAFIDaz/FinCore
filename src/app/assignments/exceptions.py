from app.core.exceptions import BusinessRuleException, ForbiddenException, NotFoundException


class AssignmentNotFoundException(NotFoundException):
    error_code = "ASSIGNMENT_NOT_FOUND"
    message = "This client has no assigned manager."


class NotAClientException(BusinessRuleException):
    error_code = "NOT_A_CLIENT"
    message = "The selected user is not a client."


class NotAManagerException(BusinessRuleException):
    error_code = "NOT_A_MANAGER"
    message = "The selected user is not a manager."


class ManagerBlockedException(BusinessRuleException):
    error_code = "MANAGER_BLOCKED"
    message = "A blocked manager cannot be assigned clients."


class ClientNotAssignedException(ForbiddenException):
    error_code = "CLIENT_NOT_ASSIGNED"
    message = "This client is not assigned to you."