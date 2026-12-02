import logging
import re

import openai
from openai import AsyncOpenAI

from app.ai.base import AIProvider, AIResponse, Message
from app.config import get_settings
from app.utils.errors import AppError

log = logging.getLogger("my-ai.openai")

_KNOWN_CODES = {
    "rate_limit_exceeded",
    "insufficient_quota",
    "credit_balance_exhausted",
    "organization_usage_limit_exceeded",
    "organization_spend_limit_exceeded",
    "project_spend_limit_exceeded",
}
_KEY_PATTERN = re.compile(r"sk-[A-Za-z0-9_\-\*]+")


def _redact(text: object) -> str:
    """Hide text that looks like an API key before it is logged."""
    return _KEY_PATTERN.sub("sk-[REDACTED]", str(text))


def _classify(code: str | None, message: str | None) -> str:
    """Make OpenAI errors easier to identify in the development log."""
    code = (code or "").lower()
    if code in _KNOWN_CODES:
        return code
    msg = (message or "").lower()
    if "credit balance" in msg:
        return "credit_balance_exhausted (guessed from message)"
    if "project" in msg and ("budget" in msg or "spend" in msg or "limit" in msg):
        return "project_spend_limit_exceeded (guessed from message)"
    if "organization" in msg and ("budget" in msg or "spend" in msg or "usage limit" in msg):
        return "organization_spend_limit_exceeded (guessed from message)"
    if "quota" in msg or "billing" in msg:
        return "insufficient_quota (guessed from message)"
    if "rate limit" in msg:
        return "rate_limit_exceeded (guessed from message)"
    return "UNKNOWN - read error.code and error.message above"


def _log_openai_error(exc: openai.APIStatusError) -> None:
    """Log useful OpenAI response details during development."""
    if get_settings().app_env != "development":
        return
    body = exc.body if isinstance(exc.body, dict) else {}
    err = body.get("error", body)
    err = err if isinstance(err, dict) else {}

    code = err.get("code") or getattr(exc, "code", None)
    err_type = err.get("type") or getattr(exc, "type", None)
    message = err.get("message") or getattr(exc, "message", None)

    # Keep only response headers useful for checking rate limits.
    headers = exc.response.headers
    useful = {
        k: v for k, v in headers.items()
        if k.lower().startswith("x-ratelimit-") or k.lower() in ("retry-after", "x-request-id")
    }

    log.warning(
        "\n===== OPENAI ERROR (development only) =====\n"
        "HTTP status : %s\n"
        "error.type  : %s\n"
        "error.code  : %s\n"
        "error.param : %s\n"
        "error.message: %s\n"
        "request id  : %s\n"
        "diagnosis   : %s\n"
        "rate-limit headers: %s\n"
        "raw error body    : %s\n"
        "===========================================",
        exc.status_code,
        err_type,
        code,
        err.get("param"),
        _redact(message),
        getattr(exc, "request_id", None) or headers.get("x-request-id"),
        _classify(code, message),
        _redact(useful),
        _redact(body),
    )


class OpenAIProvider(AIProvider):
    name = "openai"

    def __init__(self, api_key: str, model: str, max_output_tokens: int) -> None:
        if not api_key:
            raise AppError(503, "missing_api_key", "The server has no OpenAI API key configured.")
        self._client = AsyncOpenAI(api_key=api_key, timeout=30.0, max_retries=1)
        self._model = model
        self._max_tokens = max_output_tokens

    async def generate(self, messages: list[Message]) -> AIResponse:
        try:
            resp = await self._client.chat.completions.create(
                model=self._model,
                messages=[{"role": m.role, "content": m.content} for m in messages],
                max_completion_tokens=self._max_tokens,
            )
        except openai.AuthenticationError as exc:
            _log_openai_error(exc)
            raise AppError(503, "ai_auth_failed", "The AI provider rejected the server's API key.")
        except openai.RateLimitError as exc:
            _log_openai_error(exc)
            raise AppError(429, "ai_rate_limited", "The AI provider is rate limiting us or the quota is used up. Try again later.")
        except (openai.APIConnectionError, openai.APITimeoutError):
            raise AppError(502, "ai_unreachable", "Could not reach the AI provider. Check the network and try again.")
        except openai.APIStatusError as exc:
            _log_openai_error(exc)
            raise AppError(502, "ai_error", "The AI provider returned an error. Please try again.")

        text = (resp.choices[0].message.content or "").strip()
        if not text:
            raise AppError(502, "ai_empty", "The AI returned an empty answer. Please try again.")
        return AIResponse(text=text, model=self._model, provider=self.name)