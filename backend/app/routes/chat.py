from fastapi import APIRouter, Depends

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import handle_chat
from app.utils.rate_limit import rate_limit

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse, dependencies=[Depends(rate_limit)])
async def chat(req: ChatRequest) -> ChatResponse:
    return await handle_chat(req)


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
