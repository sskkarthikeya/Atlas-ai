from app.ai.base import Message
from app.ai.factory import get_provider
from app.ai.prompts import SYSTEM_PROMPT
from app.config import get_settings
from app.schemas.chat import ChatRequest, ChatResponse
from app.services import conversation_store as store
from app.utils.errors import AppError


async def handle_chat(req: ChatRequest) -> ChatResponse:
    text = req.message.strip()
    limit = get_settings().max_message_chars
    if not text:
        raise AppError(400, "empty_message", "Message cannot be empty.")
    if len(text) > limit:
        raise AppError(400, "message_too_long", f"Message is longer than {limit} characters.")

    provider = get_provider()
    conv_id = store.get_or_create(req.conversation_id)

    messages = [Message("system", SYSTEM_PROMPT), *store.history(conv_id), Message("user", text)]
    result = await provider.generate(messages)

    # Save only after the AI succeeded, so failures don't leave half conversations.
    store.append(conv_id, "user", text)
    store.append(conv_id, "assistant", result.text)

    return ChatResponse(conversation_id=conv_id, reply=result.text, provider=result.provider, model=result.model)
