from __future__ import annotations

from typing import Any

import httpx
import pytest

from vedismm.operations import OPERATIONS
from vedismm.services import SERVICE_OPERATIONS, AsyncVediSMM, VediSMM


def test_assigns_every_operation_to_exactly_one_snake_case_service_method() -> None:
    owned = [operation for methods in SERVICE_OPERATIONS.values() for operation in methods.values()]
    method_names = [name for methods in SERVICE_OPERATIONS.values() for name in methods]

    assert len(owned) == 108
    assert len(set(owned)) == 108
    assert sorted(owned) == sorted(OPERATIONS)
    assert all(name == name.lower() and name.replace("_", "").isalnum() for name in method_names)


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


def test_sync_tracking_services_send_canonical_lifecycle_and_geo_requests() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        status = 201 if request.url.path.endswith("/tracking-links") else 200
        return httpx.Response(status, json={"data": {}, "meta": {"filter": {}}})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
        sdk = VediSMM(access_token="token", client=http_client)
        sdk.tracking_links.create(
            {"destination_url": "https://example.com/a?utm_source=kept#fragment"},
            idempotency_key="create-1",
        )
        sdk.tracking_links.disable(42, if_match='"v3"')
        sdk.tracking_analytics.geo(from_date="2026-08-01", to_date="2026-08-13")

    assert [
        (
            request.method,
            request.url.raw_path.decode(),
            request.headers.get("idempotency-key"),
            request.headers.get("if-match"),
        )
        for request in requests
    ] == [
        ("POST", "/api/v1/tracking-links", "create-1", None),
        ("POST", "/api/v1/tracking-links/42/disable", None, '"v3"'),
        (
            "GET",
            "/api/v1/tracking-analytics/geo?from=2026-08-01&to=2026-08-13",
            None,
            None,
        ),
    ]


def test_sync_tracking_services_map_every_endpoint_and_follow_cursors() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        cursor = request.url.params.get("cursor")
        data: Any = []
        meta: dict[str, Any] = {
            "filter": {
                "from": "2026-08-01",
                "to": "2026-08-13",
                "link_id": None,
                "post_id": None,
                "network": None,
            },
            "next_cursor": None,
            "has_more": False,
            "limit": 1,
        }
        if request.url.path.endswith("/tracking-analytics/links"):
            data = [{"link_id": 1 if cursor is None else 2}]
            if cursor is None:
                meta.update(next_cursor="next+/=", has_more=True)
        return httpx.Response(200, json={"data": data, "meta": meta})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
        sdk = VediSMM(access_token="token", client=http_client)
        sdk.tracking_links.list(cursor="opaque +/=", limit=5)
        sdk.tracking_links.get(7)
        sdk.tracking_links.archive(7, if_match='"v4"')
        sdk.tracking_analytics.summary(
            from_date="2026-08-01",
            to_date="2026-08-13",
            link_id=7,
            post_id=9,
            network="telegram",
        )
        sdk.tracking_analytics.timeseries(from_date="2026-08-01", to_date="2026-08-13")
        rows = list(
            sdk.tracking_analytics.iter_links(
                from_date="2026-08-01",
                to_date="2026-08-13",
                network="telegram",
                limit=1,
            )
        )
        sdk.tracking_analytics.posts(from_date="2026-08-01", to_date="2026-08-13")
        sdk.tracking_analytics.sources(from_date="2026-08-01", to_date="2026-08-13")

    assert [row["link_id"] for row in rows] == [1, 2]
    assert [(request.method, request.url.raw_path.decode()) for request in requests] == [
        ("GET", "/api/v1/tracking-links?cursor=opaque+%2B%2F%3D&limit=5"),
        ("GET", "/api/v1/tracking-links/7"),
        ("POST", "/api/v1/tracking-links/7/archive"),
        (
            "GET",
            "/api/v1/tracking-analytics/summary?from=2026-08-01&to=2026-08-13"
            "&link_id=7&post_id=9&network=telegram",
        ),
        ("GET", "/api/v1/tracking-analytics/timeseries?from=2026-08-01&to=2026-08-13"),
        (
            "GET",
            "/api/v1/tracking-analytics/links?from=2026-08-01&to=2026-08-13"
            "&network=telegram&limit=1",
        ),
        (
            "GET",
            "/api/v1/tracking-analytics/links?from=2026-08-01&to=2026-08-13"
            "&network=telegram&limit=1&cursor=next%2B%2F%3D",
        ),
        ("GET", "/api/v1/tracking-analytics/posts?from=2026-08-01&to=2026-08-13"),
        ("GET", "/api/v1/tracking-analytics/sources?from=2026-08-01&to=2026-08-13"),
    ]
    assert requests[2].headers["if-match"] == '"v4"'
    assert not hasattr(sdk.tracking_links, "update")


@pytest.mark.asyncio
async def test_async_named_service_method_delegates_to_exact_operation() -> None:
    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": {"id": 9}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        sdk = AsyncVediSMM(access_token="token", client=http_client)
        result = await sdk.accounts.get_account(path={"id": 9})
    assert result.data["data"]["id"] == 9


@pytest.mark.asyncio
async def test_async_tracking_services_send_canonical_lifecycle_and_geo_requests() -> None:
    requests: list[httpx.Request] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        status = 201 if request.url.path.endswith("/tracking-links") else 200
        return httpx.Response(status, json={"data": {}, "meta": {"filter": {}}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        sdk = AsyncVediSMM(access_token="token", client=http_client)
        await sdk.tracking_links.create(
            {"destination_url": "https://example.com"},
            idempotency_key="async-create-1",
        )
        await sdk.tracking_links.disable(43, if_match='"v4"')
        await sdk.tracking_analytics.geo(from_date="2026-08-02", to_date="2026-08-13")

    assert [
        (
            request.method,
            request.url.raw_path.decode(),
            request.headers.get("idempotency-key"),
            request.headers.get("if-match"),
        )
        for request in requests
    ] == [
        ("POST", "/api/v1/tracking-links", "async-create-1", None),
        ("POST", "/api/v1/tracking-links/43/disable", None, '"v4"'),
        (
            "GET",
            "/api/v1/tracking-analytics/geo?from=2026-08-02&to=2026-08-13",
            None,
            None,
        ),
    ]


@pytest.mark.asyncio
async def test_async_tracking_services_map_every_endpoint_and_follow_cursors() -> None:
    requests: list[httpx.Request] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        cursor = request.url.params.get("cursor")
        data: Any = []
        meta: dict[str, Any] = {
            "filter": {
                "from": "2026-08-01",
                "to": "2026-08-13",
                "link_id": None,
                "post_id": None,
                "network": None,
            },
            "next_cursor": None,
            "has_more": False,
            "limit": 1,
        }
        if request.url.path.endswith("/tracking-analytics/sources"):
            data = [{"value": "first" if cursor is None else "second"}]
            if cursor is None:
                meta.update(next_cursor="next+/=", has_more=True)
        return httpx.Response(200, json={"data": data, "meta": meta})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        sdk = AsyncVediSMM(access_token="token", client=http_client)
        await sdk.tracking_links.list(cursor="opaque", limit=5)
        await sdk.tracking_links.get(8)
        await sdk.tracking_links.archive(8, if_match='"v5"')
        await sdk.tracking_analytics.summary(from_date="2026-08-01", to_date="2026-08-13")
        await sdk.tracking_analytics.timeseries(
            from_date="2026-08-01", to_date="2026-08-13", post_id=11
        )
        await sdk.tracking_analytics.links(from_date="2026-08-01", to_date="2026-08-13")
        await sdk.tracking_analytics.posts(from_date="2026-08-01", to_date="2026-08-13")
        values = [
            row["value"]
            async for row in sdk.tracking_analytics.iter_sources(
                from_date="2026-08-01",
                to_date="2026-08-13",
                network="vk",
                limit=1,
            )
        ]

    assert values == ["first", "second"]
    assert [(request.method, request.url.raw_path.decode()) for request in requests] == [
        ("GET", "/api/v1/tracking-links?cursor=opaque&limit=5"),
        ("GET", "/api/v1/tracking-links/8"),
        ("POST", "/api/v1/tracking-links/8/archive"),
        ("GET", "/api/v1/tracking-analytics/summary?from=2026-08-01&to=2026-08-13"),
        (
            "GET",
            "/api/v1/tracking-analytics/timeseries?from=2026-08-01&to=2026-08-13&post_id=11",
        ),
        ("GET", "/api/v1/tracking-analytics/links?from=2026-08-01&to=2026-08-13"),
        ("GET", "/api/v1/tracking-analytics/posts?from=2026-08-01&to=2026-08-13"),
        (
            "GET",
            "/api/v1/tracking-analytics/sources?from=2026-08-01&to=2026-08-13&network=vk&limit=1",
        ),
        (
            "GET",
            "/api/v1/tracking-analytics/sources?from=2026-08-01&to=2026-08-13"
            "&network=vk&limit=1&cursor=next%2B%2F%3D",
        ),
    ]
    assert requests[2].headers["if-match"] == '"v5"'


def _type_check_result(value: Any) -> Any:
    return value


assert _type_check_result is not None


def test_calendar_csv_and_recovery_route_and_idempotency() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"data": {}})

    csv = "scheduled_at,content\n2030-12-04 09:00,Test"
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        sdk = VediSMM(access_token="token", client=client)
        sdk.calendar.get_calendar_readiness(query={"days": 7})
        sdk.calendar.preview_calendar_import(json={"csv": csv, "account_ids": [11]})
        sdk.calendar.commit_calendar_import(
            json={"csv": csv, "account_ids": [11], "preview_hash": "reviewed"},
            idempotency_key="batch-1",
        )
        sdk.jobs.recover_post_target(
            path={"id": 41},
            json={"target_id": 53},
            idempotency_key="recovery-1",
        )
    actual = [
        (request.url.raw_path.decode(), request.headers.get("idempotency-key"))
        for request in requests
    ]
    assert actual == [
        ("/api/v1/calendar/readiness?days=7", None),
        ("/api/v1/calendar/import/preview", None),
        ("/api/v1/calendar/import/commit", "batch-1"),
        ("/api/v1/posts/41/recover", "recovery-1"),
    ]
