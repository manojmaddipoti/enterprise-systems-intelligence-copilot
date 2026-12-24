from fastapi import APIRouter, Request

from agents.orchestrator import Orchestrator
from app.core.identity import principal
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, http: Request) -> ChatResponse:
    request.user_id, request.role = principal(http, request.user_id, request.role)
    return Orchestrator().handle(request)
