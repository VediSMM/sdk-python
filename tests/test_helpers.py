from __future__ import annotations

import asyncio
from typing import Any

import pytest

from vedismm.errors import TimeoutError, VediSMMError
from vedismm.helpers import (
    JobFailedError,
    new_idempotency_key,
    paginate,
    paginate_async,
    wait_for_job,
    wait_for_job_async,
)
from vedismm.operations import OperationId
from vedismm.types import ApiResult
from vedismm.webhooks import verify_webhook_signature, verify_webhook_signature_async


def result(data: Any) -> ApiResult[Any]:
    return ApiResult(data=data, status_code=200, headers={})


def test_sync_pagination_follows_only_server_cursors_and_rejects_loops() -> None:
    cursors: list[Any] = []
    pages = [
        {"data": [1, 2], "meta": {"next_cursor": "server-next", "has_more": True, "limit": 2}},
        {"data": [3], "meta": {"next_cursor": None, "has_more": False, "limit": 2}},
    ]

    class Client:
        def call(self, operation_id: OperationId, **kwargs: Any) -> ApiResult[Any]:
            cursors.append(kwargs.get("query", {}).get("cursor"))
            return result(pages.pop(0))

    assert list(paginate(Client(), "listPosts", query={"limit": 2})) == [1, 2, 3]
    assert cursors == [None, "server-next"]

    class Looping:
        def call(self, operation_id: OperationId, **kwargs: Any) -> ApiResult[Any]:
            return result(
                {"data": [1], "meta": {"next_cursor": "same", "has_more": True, "limit": 1}}
            )

    with pytest.raises(VediSMMError, match="cursor loop"):
        list(paginate(Looping(), "listPosts"))


@pytest.mark.asyncio
async def test_async_pagination_follows_server_cursors() -> None:
    pages = [
        {"data": [1], "meta": {"next_cursor": "next", "has_more": True, "limit": 1}},
        {"data": [2], "meta": {"next_cursor": None, "has_more": False, "limit": 1}},
    ]

    class Client:
        async def call(self, operation_id: OperationId, **kwargs: Any) -> ApiResult[Any]:
            return result(pages.pop(0))

    items = [item async for item in paginate_async(Client(), "listPosts")]
    assert items == [1, 2]


def test_sync_job_wait_has_timeout_and_visible_terminal_failure() -> None:
    now = 0.0
    statuses = ["queued", "running", "succeeded"]

    class Client:
        def call(self, operation_id: OperationId, **kwargs: Any) -> ApiResult[Any]:
            return result({"data": {"id": "job", "status": statuses.pop(0)}})

    def sleep(seconds: float) -> None:
        nonlocal now
        now += seconds

    job = wait_for_job(Client(), "job", timeout=1, interval=0.1, now=lambda: now, sleep=sleep)
    assert job["status"] == "succeeded"

    class Failed:
        def call(self, operation_id: OperationId, **kwargs: Any) -> ApiResult[Any]:
            return result({"data": {"id": "job", "status": "failed"}})

    with pytest.raises(JobFailedError):
        wait_for_job(Failed(), "job")

    class Pending:
        def call(self, operation_id: OperationId, **kwargs: Any) -> ApiResult[Any]:
            return result({"data": {"id": "job", "status": "queued"}})

    now = 0.0
    with pytest.raises(TimeoutError):
        wait_for_job(Pending(), "job", timeout=0.1, interval=0.1, now=lambda: now, sleep=sleep)


@pytest.mark.asyncio
async def test_async_job_wait_and_native_cancellation() -> None:
    statuses = ["queued", "succeeded"]

    class Client:
        async def call(self, operation_id: OperationId, **kwargs: Any) -> ApiResult[Any]:
            return result({"data": {"id": "job", "status": statuses.pop(0)}})

    async def no_wait(_seconds: float) -> None:
        return None

    job = await wait_for_job_async(Client(), "job", sleep=no_wait)
    assert job["status"] == "succeeded"

    class Pending:
        async def call(self, operation_id: OperationId, **kwargs: Any) -> ApiResult[Any]:
            return result({"data": {"id": "job", "status": "queued"}})

    task = asyncio.create_task(wait_for_job_async(Pending(), "job", interval=60))
    await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


def test_idempotency_key_and_webhook_signature_with_atomic_replay() -> None:
    assert new_idempotency_key(lambda: "123e4567-e89b-42d3-a456-426614174000") == (
        "123e4567-e89b-42d3-a456-426614174000"
    )
    with pytest.raises(VediSMMError, match="UUID v4"):
        new_idempotency_key(lambda: "predictable")

    seen = set()

    class Replay:
        def claim(self, event_id: str) -> bool:
            if event_id in seen:
                return False
            seen.add(event_id)
            return True

    signature = "v1=a2797dd81ea7a742832102bb7f3ec5f95d1d9b5fa9da1098f3a21ac39fab647d"
    body = b'{"event":"post.published","id":"evt_fixture_01"}'
    replay = Replay()
    assert verify_webhook_signature(
        secret="whsec_test_vedismm_fixture",
        timestamp="1784361600",
        signature=signature,
        body=body,
        event_id="evt_fixture_01",
        replay_store=replay,
        now=1_784_361_600.0,
    )
    assert not verify_webhook_signature(
        secret="whsec_test_vedismm_fixture",
        timestamp="1784361600",
        signature=signature,
        body=body,
        event_id="evt_fixture_01",
        replay_store=replay,
        now=1_784_361_600.0,
    )
    assert not verify_webhook_signature(
        secret="whsec_test_vedismm_fixture",
        timestamp="1784361600",
        signature=signature,
        body=b"changed",
        event_id="evt_2",
        replay_store=replay,
        now=1_784_361_600.0,
    )
    assert not verify_webhook_signature(
        secret="whsec_test_vedismm_fixture",
        timestamp="1784361600",
        signature=signature,
        body=body,
        event_id="evt_3",
        replay_store=replay,
        now=1_784_362_000.001,
    )


@pytest.mark.asyncio
async def test_async_webhook_replay_store() -> None:
    class Replay:
        async def claim(self, _event_id: str) -> bool:
            return True

    assert await verify_webhook_signature_async(
        secret="whsec_test_vedismm_fixture",
        timestamp="1784361600",
        signature="v1=a2797dd81ea7a742832102bb7f3ec5f95d1d9b5fa9da1098f3a21ac39fab647d",
        body=b'{"event":"post.published","id":"evt_fixture_01"}',
        event_id="evt_fixture_01",
        replay_store=Replay(),
        now=1_784_361_600.0,
    )
