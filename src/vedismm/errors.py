from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

_SECRET_PATTERNS = (
    re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]+", re.IGNORECASE),
    re.compile(
        r'("(?:access_token|refresh_token|token|secret|password)"\s*:\s*")[^"]*(")',
        re.IGNORECASE,
    ),
    re.compile(r"((?:access_token|refresh_token|token|secret|password)=)[^&\s]*", re.IGNORECASE),
)


def redact(value: str, secrets: Iterable[str] = ()) -> str:
    safe = value
    for secret in secrets:
        if secret:
            safe = safe.replace(secret, "[REDACTED]")
    safe = _SECRET_PATTERNS[0].sub("Bearer [REDACTED]", safe)
    safe = _SECRET_PATTERNS[1].sub(r"\1[REDACTED]\2", safe)
    safe = _SECRET_PATTERNS[2].sub(r"\1[REDACTED]", safe)
    return safe[:4096]


def redact_value(value: Any, secrets: Iterable[str] = (), depth: int = 0) -> Any:
    if depth > 8:
        return "[TRUNCATED]"
    if isinstance(value, str):
        return redact(value, secrets)
    if isinstance(value, list):
        return [redact_value(item, secrets, depth + 1) for item in value[:100]]
    if isinstance(value, Mapping):
        safe = {}
        for key, item in list(value.items())[:100]:
            name = str(key)
            safe[name] = (
                "[REDACTED]"
                if re.search(r"token|secret|password|authorization", name, re.IGNORECASE)
                else redact_value(item, secrets, depth + 1)
            )
        return safe
    return value


class VediSMMError(Exception):
    def __init__(self, message: str, *, request_id: str | None = None) -> None:
        super().__init__(message)
        self.request_id = request_id


class ConfigurationError(VediSMMError):
    pass


class TransportError(VediSMMError):
    pass


class TimeoutError(TransportError):
    pass


class DecodeError(VediSMMError):
    pass


class RedirectError(VediSMMError):
    def __init__(self, status: int, *, request_id: str | None = None) -> None:
        super().__init__(f"VediSMM API redirect rejected ({status})", request_id=request_id)
        self.status = status


class ApiError(VediSMMError):
    def __init__(
        self,
        *,
        status: int,
        code: str,
        detail: str,
        errors: Any = None,
        request_id: str | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(
            f"VediSMM API error {status} ({code}): {detail}",
            request_id=request_id,
        )
        self.status = status
        self.code = code
        self.detail = detail
        self.errors = errors
        self.retry_after = retry_after


class RateLimitError(ApiError):
    pass


class PreconditionFailedError(ApiError):
    pass
