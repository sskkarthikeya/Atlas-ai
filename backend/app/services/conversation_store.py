"""Store chat messages in memory while the server is running."""
import uuid

from app.ai.base import Message

_MAX_HISTORY = 20  # messages sent to the AI each time (controls cost)
_store: dict[str, list[Message]] = {}


def get_or_create(conversation_id: str | None) -> str:
    if conversation_id and conversation_id in _store:
        return conversation_id
    new_id = uuid.uuid4().hex
    _store[new_id] = []
    return new_id


def history(conversation_id: str) -> list[Message]:
    return _store[conversation_id][-_MAX_HISTORY:]


def append(conversation_id: str, role: str, content: str) -> None:
    _store[conversation_id].append(Message(role=role, content=content))
