from __future__ import annotations

import hashlib
import hmac
import re
import time
from typing import Protocol

from .errors import ConfigurationError

_SIGNATURE = re.compile(r"^v1=([0-9a-f]{64})$")


class ReplayStore(Protocol):
    def claim(self, event_id: str) -> bool: ...


class AsyncReplayStore(Protocol):
    async def claim(self, event_id: str) -> bool: ...


def _verify(
    *,
    secret: str,
    timestamp: str,
    signature: str,
    body: bytes,
    tolerance: int,
    now: float,
) -> bool:
    if not secret:
        raise ConfigurationError("webhook secret must not be empty")
    if tolerance < 0:
        raise ConfigurationError("webhook tolerance must be non-negative")
    if not timestamp.isdigit() or len(timestamp) < 10:
        return False
    match = _SIGNATURE.fullmatch(signature)
    if match is None:
        return False
    timestamp_value = int(timestamp)
    if abs(now - timestamp_value) > tolerance:
        return False
    signed = timestamp.encode("ascii") + b"." + body
    expected = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, match.group(1))


def verify_webhook_signature(
    *,
    secret: str,
    timestamp: str,
    signature: str,
    body: bytes,
    tolerance: int = 300,
    now: float | None = None,
    event_id: str | None = None,
    replay_store: ReplayStore | None = None,
) -> bool:
    valid = _verify(
        secret=secret,
        timestamp=timestamp,
        signature=signature,
        body=body,
        tolerance=tolerance,
        now=time.time() if now is None else now,
    )
    if not valid:
        return False
    if event_id is not None and replay_store is not None:
        return replay_store.claim(event_id)
    return True


async def verify_webhook_signature_async(
    *,
    secret: str,
    timestamp: str,
    signature: str,
    body: bytes,
    tolerance: int = 300,
    now: float | None = None,
    event_id: str | None = None,
    replay_store: AsyncReplayStore | None = None,
) -> bool:
    valid = _verify(
        secret=secret,
        timestamp=timestamp,
        signature=signature,
        body=body,
        tolerance=tolerance,
        now=time.time() if now is None else now,
    )
    if not valid:
        return False
    if event_id is not None and replay_store is not None:
        return await replay_store.claim(event_id)
    return True
