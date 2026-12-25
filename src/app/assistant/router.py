from fastapi import APIRouter, Depends

from app.assistant.dependencies import get_assistant_service
from app.assistant.schemas import AnswerResponse, QuestionRequest
from app.assistant.service import AssistantService
from app.users.dependencies import get_current_user

router = APIRouter(
    prefix="/assistant", tags=["Assistant"], dependencies=[Depends(get_current_user)]
)


@router.post("/ask", response_model=AnswerResponse)
def ask(data: QuestionRequest, service: AssistantService = Depends(get_assistant_service)):
    return AnswerResponse(answer=service.ask(data.question))
