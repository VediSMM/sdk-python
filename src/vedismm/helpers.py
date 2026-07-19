from __future__ import annotations

import asyncio
import time
import uuid
from collections.abc import AsyncIterator, Callable, Iterator, Mapping
from typing import Any, Protocol, cast

from .errors import ConfigurationError, TimeoutError, VediSMMError
from .operations import OperationId
from .types import ApiResult


class SyncCaller(Protocol):
    def call(self, operation_id: OperationId, **kwargs: Any) -> ApiResult[Any]: ...


class AsyncCaller(Protocol):
    async def call(self, operation_id: OperationId, **kwargs: Any) -> ApiResult[Any]: ...


class JobFailedError(VediSMMError):
    def __init__(self, job: Mapping[str, Any]) -> None:
        super().__init__(
            f"VediSMM publication job {job.get('id', '<unknown>')} ended with status "
            f"{job.get('status', '<unknown>')}"
        )
        self.job = job


def _page(value: Any) -> tuple[list[Any], str | None]:
    if not isinstance(value, Mapping) or not isinstance(value.get("data"), list):
        raise VediSMMError("VediSMM API returned an invalid cursor page")
    meta = value.get("meta")
    if not isinstance(meta, Mapping):
        raise VediSMMError("VediSMM API returned an invalid cursor page")
    cursor = meta.get("next_cursor")
    if cursor is not None and (not isinstance(cursor, str) or not cursor):
        raise VediSMMError("VediSMM API returned an invalid next cursor")
    return value["data"], cursor


def paginate(
    client: SyncCaller,
    operation_id: OperationId,
    *,
    query: Mapping[str, Any] | None = None,
    **kwargs: Any,
) -> Iterator[Any]:
    current = query.get("cursor") if query is not None else None
    cursor = current if isinstance(current, str) else None
    seen = {cursor} if cursor is not None else set()
    while True:
        page_query = dict(query or {})
        if cursor is not None:
            page_query["cursor"] = cursor
        response = client.call(operation_id, query=page_query, **kwargs)
        items, next_cursor = _page(response.data)
        yield from items
        if next_cursor is None:
            return
        if next_cursor in seen:
            raise VediSMMError("VediSMM API cursor loop detected")
        seen.add(next_cursor)
        cursor = next_cursor


async def paginate_async(
    client: AsyncCaller,
    operation_id: OperationId,
    *,
    query: Mapping[str, Any] | None = None,
    **kwargs: Any,
) -> AsyncIterator[Any]:
    current = query.get("cursor") if query is not None else None
    cursor = current if isinstance(current, str) else None
    seen = {cursor} if cursor is not None else set()
    while True:
        page_query = dict(query or {})
        if cursor is not None:
            page_query["cursor"] = cursor
        response = await client.call(operation_id, query=page_query, **kwargs)
        items, next_cursor = _page(response.data)
        for item in items:
            yield item
        if next_cursor is None:
            return
        if next_cursor in seen:
            raise VediSMMError("VediSMM API cursor loop detected")
        seen.add(next_cursor)
        cursor = next_cursor


def _job(value: Any) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or not isinstance(value.get("data"), Mapping):
        raise VediSMMError("VediSMM API returned an invalid publication job")
    job = value["data"]
    if not isinstance(job.get("id"), str) or not isinstance(job.get("status"), str):
        raise VediSMMError("VediSMM API returned an invalid publication job")
    return cast(Mapping[str, Any], job)


def _wait_settings(timeout: float, interval: float) -> None:
    if timeout <= 0:
        raise ConfigurationError("timeout must be positive")
    if interval <= 0:
        raise ConfigurationError("interval must be positive")


def wait_for_job(
    client: SyncCaller,
    job_id: str,
    *,
    timeout: float = 120.0,
    interval: float = 1.0,
    now: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> Mapping[str, Any]:
    _wait_settings(timeout, interval)
    deadline = now() + timeout
    while True:
        job = _job(client.call("getPublicationJob", path={"job_id": job_id}).data)
        status = job["status"]
        if status in {"succeeded", "partially_succeeded"}:
            return job
        if status in {"failed", "cancelled"}:
            raise JobFailedError(job)
        remaining = deadline - now()
        if remaining <= 0:
            raise TimeoutError(f"VediSMM publication job {job_id} did not finish in time")
        sleep(min(interval, remaining))


async def wait_for_job_async(
    client: AsyncCaller,
    job_id: str,
    *,
    timeout: float = 120.0,
    interval: float = 1.0,
    now: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], Any] = asyncio.sleep,
) -> Mapping[str, Any]:
    _wait_settings(timeout, interval)
    deadline = now() + timeout
    while True:
        job = _job((await client.call("getPublicationJob", path={"job_id": job_id})).data)
        status = job["status"]
        if status in {"succeeded", "partially_succeeded"}:
            return job
        if status in {"failed", "cancelled"}:
            raise JobFailedError(job)
        remaining = deadline - now()
        if remaining <= 0:
            raise TimeoutError(f"VediSMM publication job {job_id} did not finish in time")
        await sleep(min(interval, remaining))


def new_idempotency_key(generator: Callable[[], str] = lambda: str(uuid.uuid4())) -> str:
    value = generator()
    try:
        parsed = uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        raise ConfigurationError("idempotency key generator must return a UUID v4") from None
    if parsed.version != 4 or str(parsed) != value.lower():
        raise ConfigurationError("idempotency key generator must return a UUID v4")
    return str(parsed)
