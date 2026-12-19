from __future__ import annotations

import asyncio
from typing import Any

import httpx
import pytest

from vedismm.client import AsyncVediSMM, VediSMM
from vedismm.errors import (
    ApiError,
    DecodeError,
    PreconditionFailedError,
    RateLimitError,
    RedirectError,
    TimeoutError,
    TransportError,
)


def response(status: int = 200, payload: Any = None, **headers: str) -> httpx.Response:
    return httpx.Response(
        status,
        json={"data": {"status": "ok"}} if payload is None else payload,
        headers=headers,
    )


def test_sync_builds_encoded_url_and_applies_bearer_auth_last() -> None:
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return response(200, {"data": {"id": "a/b"}}, **{"request-id": "req_1", "etag": '"4"'})

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as http_client:
        sdk = VediSMM(access_token=lambda: "secret-token", client=http_client)
        result = sdk.call(
            "getAccount",
            path={"id": "a/b"},
            query={"cursor": "x y", "active": True, "tag": ["one", "two"]},
            headers={
                "Authorization": "Bearer attacker",
                "X-API-Token": "attacker",
                "X-Trace": "trace",
            },
        )

    request = captured[0]
    assert str(request.url) == (
        "https://vedismm.ru/api/v1/accounts/a%2Fb?cursor=x+y&active=true&tag=one&tag=two"
    )
    assert request.headers["authorization"] == "Bearer secret-token"
    assert request.headers["x-api-token"] == "secret-token"
    assert request.headers["x-vedismm-client"] == "sdk-python"
    assert request.headers["accept-encoding"] == "identity"
    assert request.headers["x-trace"] == "trace"
    assert result.request_id == "req_1"
    assert result.etag == '"4"'


def test_sync_public_operations_do_not_resolve_or_send_credentials() -> None:
    provider_calls = 0

    def provider() -> str:
        nonlocal provider_calls
        provider_calls += 1
        return "unused"

    def handler(request: httpx.Request) -> httpx.Response:
        assert "authorization" not in request.headers
        assert "x-api-token" not in request.headers
        return response()

    with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
        VediSMM(access_token=provider, client=http_client).call("ping")
    assert provider_calls == 0


def test_sync_json_idempotency_retry_and_retry_after() -> None:
    calls: list[httpx.Request] = []
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) == 1:
            return response(503, {"code": "temporarily_unavailable"}, **{"retry-after": "2"})
        return response(201, {"data": {"id": 42}})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
        result = VediSMM(
            access_token="token",
            client=http_client,
            max_retries=1,
            sleep=delays.append,
        ).call(
            "createPostDraft",
            idempotency_key="stable-key",
            json={"title": "Launch", "account_ids": [1]},
        )

    assert result.data == {"data": {"id": 42}}
    assert [request.headers["idempotency-key"] for request in calls] == [
        "stable-key",
        "stable-key",
    ]
    assert calls[0].content == calls[1].content
    assert delays == [2.0]


def test_sync_does_not_retry_unsafe_request_without_key() -> None:
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return response(503, {"code": "temporarily_unavailable"})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
        sdk = VediSMM(client=http_client, max_retries=3, sleep=lambda _delay: None)
        with pytest.raises(ApiError):
            sdk.call("login", json={"email": "a@example.com", "password": "x"})
    assert calls == 1


def test_sync_maps_and_redacts_problem_details() -> None:
    token = "problem-secret-token"

    def handler(_request: httpx.Request) -> httpx.Response:
        return response(
            429,
            {
                "code": "rate_limited",
                "detail": f"slow {token}",
                "errors": {"authorization": f"Bearer {token}", "nested": {"password": token}},
            },
            **{
                "content-type": "application/problem+json",
                "retry-after": "7",
                "request-id": "req_2",
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
        sdk = VediSMM(access_token=token, client=http_client, max_retries=0)
        with pytest.raises(RateLimitError) as caught:
            sdk.call("getMe")
    error = caught.value
    assert error.status == 429
    assert error.request_id == "req_2"
    assert error.retry_after == 7.0
    assert token not in str(error)
    assert token not in repr(error.errors)

    with (
        httpx.Client(
            transport=httpx.MockTransport(
                lambda _request: response(412, {"code": "precondition_failed", "detail": "reload"})
            )
        ) as http_client,
        pytest.raises(PreconditionFailedError),
    ):
        VediSMM(client=http_client).call("updatePostDraft", path={"id": 1}, json={})


def test_sync_rejects_redirect_and_distinguishes_transport_failures() -> None:
    with (
        httpx.Client(
            transport=httpx.MockTransport(
                lambda _request: httpx.Response(
                    302, headers={"location": "https://evil.example/steal"}
                )
            )
        ) as http_client,
        pytest.raises(RedirectError),
    ):
        VediSMM(access_token="top-secret", client=http_client).call("getMe")

    token = "never-print-this-token"

    def broken(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"Bearer {token}", request=request)

    with httpx.Client(transport=httpx.MockTransport(broken)) as http_client:
        with pytest.raises(TransportError) as caught:
            VediSMM(access_token=token, client=http_client, max_retries=0).call("getMe")
    assert token not in str(caught.value)
    assert token not in repr(caught.value.__cause__)

    def timed_out(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    with httpx.Client(transport=httpx.MockTransport(timed_out)) as http_client:
        with pytest.raises(TimeoutError):
            VediSMM(client=http_client, max_retries=0).call("ping")

    with httpx.Client(
        transport=httpx.MockTransport(
            lambda _request: httpx.Response(
                200, content=b"not-json", headers={"content-type": "application/json"}
            )
        )
    ) as http_client:
        with pytest.raises(DecodeError):
            VediSMM(client=http_client).call("ping")


def test_injected_sync_client_is_not_closed() -> None:
    http_client = httpx.Client(transport=httpx.MockTransport(lambda _request: response()))
    with VediSMM(client=http_client) as sdk:
        sdk.call("ping")
    assert not http_client.is_closed
    http_client.close()


def test_sync_multipart_upload_streaming_download_and_body_limit() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            assert request.headers["content-type"].startswith("multipart/form-data; boundary=")
            assert b"tiny.png" in request.content
            assert b'name="preserve_original"\r\n\r\ntrue' in request.content
            return httpx.Response(201, json={"data": {"id": 9}})
        return httpx.Response(200, content=b"abc", headers={"content-type": "image/png"})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
        sdk = VediSMM(access_token="token", client=http_client)
        sdk.call(
            "uploadMedia",
            files={
                "file": ("tiny.png", b"x", "image/png"),
                "preserve_original": (None, "true"),
            },
        )
        with sdk.stream("getMediaContent", path={"id": 9}) as streamed:
            assert b"".join(streamed.iter_bytes()) == b"abc"
        assert streamed.is_closed

    with httpx.Client(
        transport=httpx.MockTransport(lambda _request: httpx.Response(200, json={"data": "large"}))
    ) as http_client:
        with pytest.raises(DecodeError, match="configured limit"):
            VediSMM(client=http_client, max_response_bytes=2).call("ping")


@pytest.mark.asyncio
async def test_async_client_has_equivalent_auth_retry_and_error_semantics() -> None:
    calls: list[httpx.Request] = []
    delays: list[float] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) == 1:
            return response(503, {"code": "temporarily_unavailable"})
        return response(200, {"data": {"id": 1}}, **{"request-id": "req_async"})

    async def sleep(delay: float) -> None:
        delays.append(delay)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        sdk = AsyncVediSMM(
            access_token=lambda: asyncio.sleep(0, result="async-token"),
            client=http_client,
            max_retries=1,
            retry_base_delay=0.01,
            random=lambda: 0.0,
            sleep=sleep,
        )
        result = await sdk.call("getAccount", path={"id": 1})
        assert not http_client.is_closed

    assert result.request_id == "req_async"
    assert [request.headers["authorization"] for request in calls] == [
        "Bearer async-token",
        "Bearer async-token",
    ]
    assert delays == [0.005]


@pytest.mark.asyncio
async def test_async_native_cancellation_propagates() -> None:
    async def handler(_request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(60)
        return response()

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        task = asyncio.create_task(AsyncVediSMM(client=http_client).call("ping"))
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task


@pytest.mark.asyncio
async def test_async_streaming_download() -> None:
    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"abc", headers={"content-type": "image/png"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        sdk = AsyncVediSMM(access_token="token", client=http_client)
        async with sdk.stream("getMediaContent", path={"id": 9}) as streamed:
            chunks = [chunk async for chunk in streamed.aiter_bytes()]
            assert b"".join(chunks) == b"abc"
