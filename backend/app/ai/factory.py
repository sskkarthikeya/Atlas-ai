from functools import lru_cache

from app.ai.base import AIProvider
from app.ai.gemini_provider import GeminiProvider
from app.ai.openai_provider import OpenAIProvider
from app.config import get_settings
from app.utils.errors import AppError


@lru_cache
def get_provider() -> AIProvider:
    """Return the provider selected in the environment settings."""
    s = get_settings()
    if s.ai_provider == "gemini":
        return GeminiProvider(s.gemini_api_key, s.gemini_model, s.max_output_tokens)
    if s.ai_provider == "openai":
        return OpenAIProvider(s.openai_api_key, s.openai_model, s.max_output_tokens)
    raise AppError(503, "unknown_provider", f"AI_PROVIDER '{s.ai_provider}' is not supported yet.")