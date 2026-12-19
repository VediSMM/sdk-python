from __future__ import annotations

import asyncio
import inspect
import json as json_module
import random as random_module
import re
import time
from collections.abc import AsyncIterator, Awaitable, Iterator, Mapping, Sequence
from contextlib import asynccontextmanager, contextmanager
from email.utils import parsedate_to_datetime
from typing import (
    Any,
    Callable,
    Literal,
    TypedDict,
    TypeVar,
    Union,
    overload,
)
from urllib.parse import quote, urlencode, urlsplit, urlunsplit

import httpx
from typing_extensions import Unpack

from .errors import (
    ApiError,
    ConfigurationError,
    DecodeError,
    PreconditionFailedError,
    RateLimitError,
    RedirectError,
    TimeoutError,
    TransportError,
    redact,
    redact_value,
)
from .operations import OPERATIONS, Operation, OperationId
from .types import (
    ApiResult,
    TrackingAnalyticsGeoResponse,
    TrackingAnalyticsLinkListResponse,
    TrackingAnalyticsPostListResponse,
    TrackingAnalyticsSourceListResponse,
    TrackingAnalyticsSummaryResponse,
    TrackingAnalyticsTimeseriesResponse,
    TrackingLinkListResponse,
    TrackingLinkResponse,
)

DEFAULT_BASE_URL = "https://vedismm.ru/api/v1"
_UNSET = object()
_RETRY_STATUSES = frozenset({429, 502, 503, 504})
_IDEMPOTENT_METHODS = frozenset({"get", "put", "delete"})
_PATH_PARAMETER = re.compile(r"\{([^}]+)\}")

QueryScalar = Union[str, int, float, bool, None]
QueryValue = Union[QueryScalar, Sequence[QueryScalar]]
Query = Mapping[str, QueryValue]
TokenProvider = Union[str, Callable[[], str]]
AsyncTokenProvider = Union[str, Callable[[], Union[str, Awaitable[str]]]]
Sleep = Callable[[float], None]
AsyncSleep = Callable[[float], Awaitable[None]]
_SyncClientT = TypeVar("_SyncClientT", bound="VediSMMClient")
_AsyncClientT = TypeVar("_AsyncClientT", bound="AsyncVediSMMClient")


class TrackingOperationResponseMap(TypedDict):
    archiveTrackingLink: TrackingLinkResponse
    createTrackingLink: TrackingLinkResponse
    disableTrackingLink: TrackingLinkResponse
    getTrackingAnalyticsGeo: TrackingAnalyticsGeoResponse
    getTrackingAnalyticsSummary: TrackingAnalyticsSummaryResponse
    getTrackingAnalyticsTimeseries: TrackingAnalyticsTimeseriesResponse
    getTrackingLink: TrackingLinkResponse
    listTrackingAnalyticsLinks: TrackingAnalyticsLinkListResponse
    listTrackingAnalyticsPosts: TrackingAnalyticsPostListResponse
    listTrackingAnalyticsSources: TrackingAnalyticsSourceListResponse
    listTrackingLinks: TrackingLinkListResponse


_TrackingLinkOperationId = Literal[
    "archiveTrackingLink",
    "createTrackingLink",
    "disableTrackingLink",
    "getTrackingLink",
]


class _CallOptions(TypedDict, total=False):
    path: Mapping[str, str | int]
    query: Query
    json: Any
    content: str | bytes
    files: Mapping[str, Any]
    headers: Mapping[str, str]
    idempotency_key: str
    if_match: str
    timeout: float


def _positive(name: str, value: int | float, *, allow_zero: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigurationError(f"{name} must be numeric")
    numeric = float(value)
    if numeric < 0 if allow_zero else numeric <= 0:
        qualifier = "non-negative" if allow_zero else "positive"
        raise ConfigurationError(f"{name} must be {qualifier}")
    return numeric


def _normalize_base_url(raw: str) -> str:
    parsed = urlsplit(raw)
    local = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    if not parsed.scheme or not parsed.netloc:
        raise ConfigurationError("base_url must be an absolute HTTP(S) URL")
    if parsed.scheme != "https" and not (parsed.scheme == "http" and local):
        raise ConfigurationError("base_url must use HTTPS (HTTP is allowed only for localhost)")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ConfigurationError("base_url must not contain credentials, query, or fragment")
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path.rstrip("/"), "", ""))


def _render_path(template: str, parameters: Mapping[str, str | int] | None) -> str:
    provided = parameters or {}
    used = set()

    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        value = provided.get(name)
        if value is None or not str(value):
            raise ConfigurationError(f"missing path parameter: {name}")
        used.add(name)
        return quote(str(value), safe="")

    rendered = _PATH_PARAMETER.sub(replace, template)
    unused = sorted(set(provided) - used)
    if unused:
        raise ConfigurationError(f"unused path parameter: {', '.join(unused)}")
    return rendered


def _query_pairs(query: Query | None) -> Sequence[tuple[str, str]]:
    pairs = []
    for name, raw in (query or {}).items():
        values = raw if isinstance(raw, Sequence) and not isinstance(raw, (str, bytes)) else (raw,)
        for value in values:
            if isinstance(value, bool):
                encoded = "true" if value else "false"
            elif value is None:
                encoded = ""
            else:
                encoded = str(value)
            pairs.append((name, encoded))
    return pairs


def _url(
    base_url: str, operation: Operation, path: Mapping[str, str | int] | None, query: Query | None
) -> str:
    rendered = f"{base_url}{_render_path(operation.path, path)}"
    pairs = _query_pairs(query)
    return rendered if not pairs else f"{rendered}?{urlencode(pairs)}"


def _retry_after(headers: httpx.Headers) -> float | None:
    value = headers.get("retry-after")
    if value is None:
        return None
    if value.isdigit():
        return min(float(value), 30.0)
    try:
        seconds = parsedate_to_datetime(value).timestamp() - time.time()
    except (TypeError, ValueError, OverflowError):
        return None
    return max(0.0, min(seconds, 30.0))


def _safe_headers(
    custom: Mapping[str, str] | None,
    *,
    token: str | None,
    idempotency_key: str | None,
    if_match: str | None,
) -> dict[str, str]:
    headers = httpx.Headers(custom)
    for name in (
        "authorization",
        "x-api-token",
        "idempotency-key",
        "if-match",
        "host",
        "content-length",
    ):
        headers.pop(name, None)
    headers["accept"] = "application/json"
    if "accept-encoding" not in headers:
        headers["accept-encoding"] = "identity"
    if token is not None:
        headers["authorization"] = f"Bearer {token}"
        headers["x-api-token"] = token
        headers.setdefault("x-vedismm-client", "sdk-python")
    if idempotency_key is not None:
        if not idempotency_key or "\r" in idempotency_key or "\n" in idempotency_key:
            raise ConfigurationError("idempotency_key is empty or invalid")
        headers["idempotency-key"] = idempotency_key
    if if_match is not None:
        headers["if-match"] = if_match
    return dict(headers)


def _request_arguments(
    *,
    json: Any,
    content: str | bytes | None,
    files: Mapping[str, Any] | None,
) -> tuple[dict[str, Any], bool]:
    selected = int(json is not _UNSET) + int(content is not None) + int(files is not None)
    if selected > 1:
        raise ConfigurationError("use only one of json, content, or files")
    if json is not _UNSET:
        return {"json": json}, True
    if content is not None:
        return {"content": content}, True
    if files is not None:
        return {"files": files}, False
    return {}, True


def _problem(response: httpx.Response, secrets: Sequence[str], max_bytes: int) -> ApiError:
    raw = response.content[:max_bytes]
    try:
        parsed = json_module.loads(raw) if raw else {}
    except (UnicodeDecodeError, json_module.JSONDecodeError):
        parsed = {}
    if not isinstance(parsed, Mapping):
        parsed = {}
    request_id_value = response.headers.get("request-id") or parsed.get("request_id")
    request_id = request_id_value if isinstance(request_id_value, str) else None
    code = redact(str(parsed.get("code", f"http_{response.status_code}")), secrets)
    detail = redact(str(parsed.get("detail", f"HTTP {response.status_code}")), secrets)
    kwargs = {
        "status": response.status_code,
        "code": code,
        "detail": detail,
        "errors": redact_value(parsed.get("errors"), secrets),
        "request_id": request_id,
        "retry_after": _retry_after(response.headers),
    }
    if response.status_code == 429:
        return RateLimitError(**kwargs)
    if response.status_code == 412:
        return PreconditionFailedError(**kwargs)
    return ApiError(**kwargs)


def _decode(
    response: httpx.Response, secrets: Sequence[str], max_response_bytes: int, max_error_bytes: int
) -> ApiResult[Any]:
    request_id = response.headers.get("request-id")
    etag = response.headers.get("etag")
    if 300 <= response.status_code < 400:
        raise RedirectError(response.status_code, request_id=request_id)
    if response.is_error:
        raise _problem(response, secrets, max_error_bytes)
    if response.status_code in {204, 205}:
        data: Any = None
    elif len(response.content) > max_response_bytes:
        raise DecodeError(
            f"response exceeds configured limit of {max_response_bytes} bytes",
            request_id=request_id,
        )
    elif "json" in response.headers.get("content-type", "").lower():
        try:
            data = response.json()
        except (UnicodeDecodeError, json_module.JSONDecodeError) as cause:
            safe = redact(str(cause), secrets)
            raise DecodeError(
                "VediSMM API returned invalid JSON", request_id=request_id
            ) from ValueError(safe)
    else:
        data = response.content
    return ApiResult(
        data=data,
        status_code=response.status_code,
        headers=dict(response.headers),
        request_id=request_id,
        etag=etag,
    )


def _bounded_sync(response: httpx.Response, limit: int) -> bytes:
    chunks = []
    size = 0
    for chunk in response.iter_bytes():
        size += len(chunk)
        if size > limit:
            raise DecodeError(
                f"response exceeds configured limit of {limit} bytes",
                request_id=response.headers.get("request-id"),
            )
        chunks.append(chunk)
    return b"".join(chunks)


async def _bounded_async(response: httpx.Response, limit: int) -> bytes:
    chunks = []
    size = 0
    async for chunk in response.aiter_bytes():
        size += len(chunk)
        if size > limit:
            raise DecodeError(
                f"response exceeds configured limit of {limit} bytes",
                request_id=response.headers.get("request-id"),
            )
        chunks.append(chunk)
    return b"".join(chunks)


def _buffered(response: httpx.Response, body: bytes) -> httpx.Response:
    return httpx.Response(
        response.status_code,
        headers=response.headers,
        content=body,
        request=response.request,
        extensions=response.extensions,
    )


class VediSMMClient:
    def __init__(
        self,
        *,
        access_token: TokenProvider | None = None,
        base_url: str = DEFAULT_BASE_URL,
        client: httpx.Client | None = None,
        timeout: float = 30.0,
        max_retries: int = 2,
        retry_base_delay: float = 0.2,
        max_response_bytes: int = 16 * 1024 * 1024,
        max_error_bytes: int = 64 * 1024,
        random: Callable[[], float] = random_module.random,
        sleep: Sleep = time.sleep,
    ) -> None:
        self._access_token = access_token
        self.base_url = _normalize_base_url(base_url)
        self._timeout = _positive("timeout", timeout)
        self._max_retries = int(_positive("max_retries", max_retries, allow_zero=True))
        self._retry_base_delay = _positive("retry_base_delay", retry_base_delay)
        self._max_response_bytes = int(_positive("max_response_bytes", max_response_bytes))
        self._max_error_bytes = int(_positive("max_error_bytes", max_error_bytes))
        self._random = random
        self._sleep = sleep
        self._client = client or httpx.Client(follow_redirects=False)
        self._owns_client = client is None

    def __repr__(self) -> str:
        return f"VediSMMClient(base_url={self.base_url!r})"

    def __enter__(self: _SyncClientT) -> _SyncClientT:
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client and not self._client.is_closed:
            self._client.close()

    def _token(self) -> str | None:
        if self._access_token is None:
            return None
        try:
            token = self._access_token() if callable(self._access_token) else self._access_token
        except Exception:
            raise ConfigurationError("access token provider failed") from None
        if not token or "\r" in token or "\n" in token:
            raise ConfigurationError("access token is empty or invalid")
        return token

    @overload
    def call(
        self, operation_id: _TrackingLinkOperationId, **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingLinkResponse]: ...

    @overload
    def call(
        self, operation_id: Literal["listTrackingLinks"], **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingLinkListResponse]: ...

    @overload
    def call(
        self, operation_id: Literal["getTrackingAnalyticsSummary"], **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingAnalyticsSummaryResponse]: ...

    @overload
    def call(
        self,
        operation_id: Literal["getTrackingAnalyticsTimeseries"],
        **kwargs: Unpack[_CallOptions],
    ) -> ApiResult[TrackingAnalyticsTimeseriesResponse]: ...

    @overload
    def call(
        self, operation_id: Literal["listTrackingAnalyticsLinks"], **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingAnalyticsLinkListResponse]: ...

    @overload
    def call(
        self, operation_id: Literal["listTrackingAnalyticsPosts"], **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingAnalyticsPostListResponse]: ...

    @overload
    def call(
        self, operation_id: Literal["listTrackingAnalyticsSources"], **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingAnalyticsSourceListResponse]: ...

    @overload
    def call(
        self, operation_id: Literal["getTrackingAnalyticsGeo"], **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingAnalyticsGeoResponse]: ...

    @overload
    def call(self, operation_id: OperationId, **kwargs: Unpack[_CallOptions]) -> ApiResult[Any]: ...

    def call(
        self,
        operation_id: OperationId,
        *,
        path: Mapping[str, str | int] | None = None,
        query: Query | None = None,
        json: Any = _UNSET,
        content: str | bytes | None = None,
        files: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        idempotency_key: str | None = None,
        if_match: str | None = None,
        timeout: float | None = None,
    ) -> ApiResult[Any]:
        operation = OPERATIONS[operation_id]
        token = self._token() if operation.authenticated else None
        secrets = [] if token is None else [token]
        request_arguments, reusable = _request_arguments(json=json, content=content, files=files)
        can_retry = reusable and (
            operation.method in _IDEMPOTENT_METHODS or idempotency_key is not None
        )
        request_headers = _safe_headers(
            headers,
            token=token,
            idempotency_key=idempotency_key,
            if_match=if_match,
        )
        request_url = _url(self.base_url, operation, path, query)

        for attempt in range(self._max_retries + 1):
            retry_response = False
            retry_delay: float | None = None
            try:
                with self._client.stream(
                    operation.method,
                    request_url,
                    headers=request_headers,
                    timeout=self._timeout if timeout is None else _positive("timeout", timeout),
                    follow_redirects=False,
                    **request_arguments,
                ) as streamed:
                    if (
                        can_retry
                        and attempt < self._max_retries
                        and streamed.status_code in _RETRY_STATUSES
                    ):
                        retry_response = True
                        retry_delay = _retry_after(streamed.headers)
                    else:
                        limit = (
                            self._max_error_bytes
                            if streamed.status_code >= 300
                            else self._max_response_bytes
                        )
                        response = _buffered(streamed, _bounded_sync(streamed, limit))
            except httpx.TimeoutException:
                if can_retry and attempt < self._max_retries:
                    self._wait(attempt, None)
                    continue
                raise TimeoutError("VediSMM API request timed out") from None
            except httpx.RequestError as cause:
                if can_retry and attempt < self._max_retries:
                    self._wait(attempt, None)
                    continue
                safe = redact(str(cause), secrets)
                raise TransportError(f"VediSMM API transport failed: {safe}") from RuntimeError(
                    safe
                )
            if retry_response:
                self._wait(attempt, retry_delay)
                continue
            return _decode(response, secrets, self._max_response_bytes, self._max_error_bytes)
        raise AssertionError("unreachable")

    @contextmanager
    def stream(
        self,
        operation_id: OperationId,
        *,
        path: Mapping[str, str | int] | None = None,
        query: Query | None = None,
        headers: Mapping[str, str] | None = None,
        if_match: str | None = None,
        timeout: float | None = None,
    ) -> Iterator[httpx.Response]:
        operation = OPERATIONS[operation_id]
        token = self._token() if operation.authenticated else None
        secrets = [] if token is None else [token]
        request_headers = _safe_headers(
            headers,
            token=token,
            idempotency_key=None,
            if_match=if_match,
        )
        request_url = _url(self.base_url, operation, path, query)
        try:
            with self._client.stream(
                operation.method,
                request_url,
                headers=request_headers,
                timeout=self._timeout if timeout is None else _positive("timeout", timeout),
                follow_redirects=False,
            ) as response:
                request_id = response.headers.get("request-id")
                if 300 <= response.status_code < 400:
                    raise RedirectError(response.status_code, request_id=request_id)
                if response.is_error:
                    buffered = _buffered(
                        response,
                        _bounded_sync(response, self._max_error_bytes),
                    )
                    raise _problem(buffered, secrets, self._max_error_bytes)
                yield response
        except (ApiError, DecodeError, RedirectError):
            raise
        except httpx.TimeoutException:
            raise TimeoutError("VediSMM API request timed out") from None
        except httpx.RequestError as cause:
            safe = redact(str(cause), secrets)
            raise TransportError(f"VediSMM API transport failed: {safe}") from RuntimeError(safe)

    def _wait(self, attempt: int, retry_after: float | None) -> None:
        exponential = min(self._retry_base_delay * (2**attempt), 5.0)
        jittered = exponential * (0.5 + min(1.0, max(0.0, self._random())) * 0.5)
        self._sleep(retry_after if retry_after is not None else jittered)


class AsyncVediSMMClient:
    def __init__(
        self,
        *,
        access_token: AsyncTokenProvider | None = None,
        base_url: str = DEFAULT_BASE_URL,
        client: httpx.AsyncClient | None = None,
        timeout: float = 30.0,
        max_retries: int = 2,
        retry_base_delay: float = 0.2,
        max_response_bytes: int = 16 * 1024 * 1024,
        max_error_bytes: int = 64 * 1024,
        random: Callable[[], float] = random_module.random,
        sleep: AsyncSleep = asyncio.sleep,
    ) -> None:
        self._access_token = access_token
        self.base_url = _normalize_base_url(base_url)
        self._timeout = _positive("timeout", timeout)
        self._max_retries = int(_positive("max_retries", max_retries, allow_zero=True))
        self._retry_base_delay = _positive("retry_base_delay", retry_base_delay)
        self._max_response_bytes = int(_positive("max_response_bytes", max_response_bytes))
        self._max_error_bytes = int(_positive("max_error_bytes", max_error_bytes))
        self._random = random
        self._sleep = sleep
        self._client = client or httpx.AsyncClient(follow_redirects=False)
        self._owns_client = client is None

    def __repr__(self) -> str:
        return f"AsyncVediSMMClient(base_url={self.base_url!r})"

    async def __aenter__(self: _AsyncClientT) -> _AsyncClientT:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_client and not self._client.is_closed:
            await self._client.aclose()

    async def _token(self) -> str | None:
        if self._access_token is None:
            return None
        try:
            value = self._access_token() if callable(self._access_token) else self._access_token
            token = await value if inspect.isawaitable(value) else value
        except Exception:
            raise ConfigurationError("access token provider failed") from None
        if not isinstance(token, str) or not token or "\r" in token or "\n" in token:
            raise ConfigurationError("access token is empty or invalid")
        return token

    @overload
    async def call(
        self, operation_id: _TrackingLinkOperationId, **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingLinkResponse]: ...

    @overload
    async def call(
        self, operation_id: Literal["listTrackingLinks"], **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingLinkListResponse]: ...

    @overload
    async def call(
        self, operation_id: Literal["getTrackingAnalyticsSummary"], **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingAnalyticsSummaryResponse]: ...

    @overload
    async def call(
        self,
        operation_id: Literal["getTrackingAnalyticsTimeseries"],
        **kwargs: Unpack[_CallOptions],
    ) -> ApiResult[TrackingAnalyticsTimeseriesResponse]: ...

    @overload
    async def call(
        self, operation_id: Literal["listTrackingAnalyticsLinks"], **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingAnalyticsLinkListResponse]: ...

    @overload
    async def call(
        self, operation_id: Literal["listTrackingAnalyticsPosts"], **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingAnalyticsPostListResponse]: ...

    @overload
    async def call(
        self, operation_id: Literal["listTrackingAnalyticsSources"], **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingAnalyticsSourceListResponse]: ...

    @overload
    async def call(
        self, operation_id: Literal["getTrackingAnalyticsGeo"], **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[TrackingAnalyticsGeoResponse]: ...

    @overload
    async def call(
        self, operation_id: OperationId, **kwargs: Unpack[_CallOptions]
    ) -> ApiResult[Any]: ...

    async def call(
        self,
        operation_id: OperationId,
        *,
        path: Mapping[str, str | int] | None = None,
        query: Query | None = None,
        json: Any = _UNSET,
        content: str | bytes | None = None,
        files: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        idempotency_key: str | None = None,
        if_match: str | None = None,
        timeout: float | None = None,
    ) -> ApiResult[Any]:
        operation = OPERATIONS[operation_id]
        token = await self._token() if operation.authenticated else None
        secrets = [] if token is None else [token]
        request_arguments, reusable = _request_arguments(json=json, content=content, files=files)
        can_retry = reusable and (
            operation.method in _IDEMPOTENT_METHODS or idempotency_key is not None
        )
        request_headers = _safe_headers(
            headers,
            token=token,
            idempotency_key=idempotency_key,
            if_match=if_match,
        )
        request_url = _url(self.base_url, operation, path, query)

        for attempt in range(self._max_retries + 1):
            retry_response = False
            retry_delay: float | None = None
            try:
                async with self._client.stream(
                    operation.method,
                    request_url,
                    headers=request_headers,
                    timeout=self._timeout if timeout is None else _positive("timeout", timeout),
                    follow_redirects=False,
                    **request_arguments,
                ) as streamed:
                    if (
                        can_retry
                        and attempt < self._max_retries
                        and streamed.status_code in _RETRY_STATUSES
                    ):
                        retry_response = True
                        retry_delay = _retry_after(streamed.headers)
                    else:
                        limit = (
                            self._max_error_bytes
                            if streamed.status_code >= 300
                            else self._max_response_bytes
                        )
                        response = _buffered(streamed, await _bounded_async(streamed, limit))
            except asyncio.CancelledError:
                raise
            except httpx.TimeoutException:
                if can_retry and attempt < self._max_retries:
                    await self._wait(attempt, None)
                    continue
                raise TimeoutError("VediSMM API request timed out") from None
            except httpx.RequestError as cause:
                if can_retry and attempt < self._max_retries:
                    await self._wait(attempt, None)
                    continue
                safe = redact(str(cause), secrets)
                raise TransportError(f"VediSMM API transport failed: {safe}") from RuntimeError(
                    safe
                )
            if retry_response:
                await self._wait(attempt, retry_delay)
                continue
            return _decode(response, secrets, self._max_response_bytes, self._max_error_bytes)
        raise AssertionError("unreachable")

    @asynccontextmanager
    async def stream(
        self,
        operation_id: OperationId,
        *,
        path: Mapping[str, str | int] | None = None,
        query: Query | None = None,
        headers: Mapping[str, str] | None = None,
        if_match: str | None = None,
        timeout: float | None = None,
    ) -> AsyncIterator[httpx.Response]:
        operation = OPERATIONS[operation_id]
        token = await self._token() if operation.authenticated else None
        secrets = [] if token is None else [token]
        request_headers = _safe_headers(
            headers,
            token=token,
            idempotency_key=None,
            if_match=if_match,
        )
        request_url = _url(self.base_url, operation, path, query)
        try:
            async with self._client.stream(
                operation.method,
                request_url,
                headers=request_headers,
                timeout=self._timeout if timeout is None else _positive("timeout", timeout),
                follow_redirects=False,
            ) as response:
                request_id = response.headers.get("request-id")
                if 300 <= response.status_code < 400:
                    raise RedirectError(response.status_code, request_id=request_id)
                if response.is_error:
                    buffered = _buffered(
                        response,
                        await _bounded_async(response, self._max_error_bytes),
                    )
                    raise _problem(buffered, secrets, self._max_error_bytes)
                yield response
        except (ApiError, DecodeError, RedirectError):
            raise
        except asyncio.CancelledError:
            raise
        except httpx.TimeoutException:
            raise TimeoutError("VediSMM API request timed out") from None
        except httpx.RequestError as cause:
            safe = redact(str(cause), secrets)
            raise TransportError(f"VediSMM API transport failed: {safe}") from RuntimeError(safe)

    async def _wait(self, attempt: int, retry_after: float | None) -> None:
        exponential = min(self._retry_base_delay * (2**attempt), 5.0)
        jittered = exponential * (0.5 + min(1.0, max(0.0, self._random())) * 0.5)
        await self._sleep(retry_after if retry_after is not None else jittered)


# Backwards-compatible module aliases. The package root exports the service-rich
# subclasses from vedismm.services.
VediSMM = VediSMMClient
AsyncVediSMM = AsyncVediSMMClient
