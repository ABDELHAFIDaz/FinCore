from app.core.exceptions import DBMSException


class AssistantException(DBMSException):
    status_code = 502
    error_code = "ASSISTANT_ERROR"
    message = "The assistant could not answer. Please try again."


class AssistantUnavailableException(AssistantException):
    status_code = 503
    error_code = "ASSISTANT_UNAVAILABLE"
    message = "The assistant is unavailable. Please try again later."


class AssistantTimeoutException(AssistantException):
    status_code = 504
    error_code = "ASSISTANT_TIMEOUT"
    message = "The assistant took too long to answer."
