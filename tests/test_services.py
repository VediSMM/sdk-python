from __future__ import annotations

from typing import Any

import httpx
import pytest

from vedismm.operations import OPERATIONS
from vedismm.services import SERVICE_OPERATIONS, AsyncVediSMM, VediSMM


def test_assigns_every_operation_to_exactly_one_snake_case_service_method() -> None:
    owned = [operation for methods in SERVICE_OPERATIONS.values() for operation in methods.values()]
    method_names = [name for methods in SERVICE_OPERATIONS.values() for name in methods]

    assert len(owned) == 83
    assert len(set(owned)) == 83
    assert sorted(owned) == sorted(OPERATIONS)
    assert all(
        name == name.lower()
        and "_" in name
        or name in {"login", "logout", "ping", "refresh", "register"}
        for name in method_names
    )


def test_sync_named_service_method_delegates_to_exact_operation() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(201, json={"data": {"id": 7}})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
        sdk = VediSMM(access_token="token", client=http_client)
        result = sdk.posts.create_post_draft(
            idempotency_key="post-1",
            json={"title": "Post", "account_ids": [2]},
        )

    assert result.data["data"]["id"] == 7
    assert requests[0].method == "POST"
    assert str(requests[0].url) == "https://vedismm.ru/api/v1/posts"
    assert callable(sdk.webhooks.retry_webhook_delivery)
    assert callable(sdk.system.get_open_api)


@pytest.mark.asyncio
async def test_async_named_service_method_delegates_to_exact_operation() -> None:
    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": {"id": 9}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        sdk = AsyncVediSMM(access_token="token", client=http_client)
        result = await sdk.accounts.get_account(path={"id": 9})
    assert result.data["data"]["id"] == 9


def _type_check_result(value: Any) -> Any:
    return value


assert _type_check_result is not None
