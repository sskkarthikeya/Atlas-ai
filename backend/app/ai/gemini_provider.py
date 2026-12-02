import logging
import re

import httpx
from google import genai
from google.genai import errors, types

from app.ai.base import AIProvider, AIResponse, Message
from app.config import get_settings
from app.utils.errors import AppError

log = logging.getLogger("my-ai.gemini")
_KEY_PATTERN = re.compile(r"AIza[0-9A-Za-z_\-]{20,}")


def _log_gemini_error(exc: errors.APIError) -> None:
    """Log Gemini errors during development without exposing the API key."""
    if get_settings().app_env != "development":
        return
    log.warning(
        "\n===== GEMINI ERROR (development only) =====\n"
        "HTTP code : %s\nstatus    : %s\nmessage   : %s\n"
        "===========================================",
        exc.code, exc.status, _KEY_PATTERN.sub("[REDACTED]", str(exc.message)),
    )


class GeminiProvider(AIProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: str, max_output_tokens: int) -> None:
        if not api_key:
            raise AppError(503, "missing_api_key", "The server has no Gemini API key configured.")
        if not model:
            raise AppError(503, "missing_model", "GEMINI_MODEL is not set in backend/.env.")
        # The SDK timeout is set in milliseconds.
        self._client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=30_000))
        self._model = model
        self._max_tokens = max_output_tokens

    async def generate(self, messages: list[Message]) -> AIResponse:
        # Gemini receives the system prompt separately and uses "model" for assistant messages.
        system = "\n\n".join(m.content for m in messages if m.role == "system") or None
        contents = [
            types.Content(role="model" if m.role == "assistant" else "user", parts=[types.Part(text=m.content)])
            for m in messages
            if m.role != "system"
        ]
        try:
            resp = await self._client.aio.models.generate_content(
                model=self._model,
                contents=contents,
                config=types.GenerateContentConfig(system_instruction=system, max_output_tokens=self._max_tokens),
            )
        except errors.APIError as exc:
            _log_gemini_error(exc)
            raise self._map_error(exc)
        except (httpx.TimeoutException, httpx.TransportError):
            raise AppError(502, "ai_unreachable", "Could not reach the AI provider. Check the network and try again.")

        text = (resp.text or "").strip()
        if not text:
            reason = resp.candidates[0].finish_reason if resp.candidates else None
            if resp.prompt_feedback and resp.prompt_feedback.block_reason:
                raise AppError(422, "ai_blocked", "The AI provider declined to answer this message.")
            if reason and "MAX_TOKENS" in str(reason):
                raise AppError(502, "ai_truncated", "The answer was cut off before any text. Increase MAX_OUTPUT_TOKENS in backend/.env.")
            raise AppError(502, "ai_empty", "The AI returned an empty answer. Please try again.")
        return AIResponse(text=text, model=self._model, provider=self.name)

    @staticmethod
    def _map_error(exc: errors.APIError) -> AppError:
        code = exc.code or 0
        status = (exc.status or "").upper()
        msg = str(exc.message or "").lower()
        if code == 429 or status == "RESOURCE_EXHAUSTED":
            return AppError(429, "ai_rate_limited", "The Gemini free-tier limit was reached. Wait a minute and try again, or check your quota in Google AI Studio.")
        if code == 404 or status == "NOT_FOUND":
            return AppError(503, "ai_model_unavailable", "The Gemini model in GEMINI_MODEL is not available. Check the model name in Google AI Studio.")
        if code in (401, 403) or "api key" in msg or status in ("UNAUTHENTICATED", "PERMISSION_DENIED"):
            return AppError(503, "ai_auth_failed", "Gemini rejected the server's API key. Check GEMINI_API_KEY in backend/.env.")
        if code == 400 or status in ("INVALID_ARGUMENT", "FAILED_PRECONDITION"):
            if "api key" in msg:
                return AppError(503, "ai_auth_failed", "Gemini rejected the server's API key. Check GEMINI_API_KEY in backend/.env.")
            return AppError(502, "ai_bad_request", "Gemini rejected the request. Check the server log for details.")
        return AppError(502, "ai_error", "The AI provider returned an error. Please try again.")