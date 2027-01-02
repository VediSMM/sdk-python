from __future__ import annotations

from collections.abc import AsyncIterator, Iterator, Mapping
from types import MappingProxyType
from typing import Any, Callable, cast

from .client import AsyncVediSMMClient, VediSMMClient
from .helpers import paginate, paginate_async
from .operations import OperationId
from .types import (
    ApiResult,
    TrackingAnalyticsGeoResponse,
    TrackingAnalyticsLinkListResponse,
    TrackingAnalyticsLinkRow,
    TrackingAnalyticsPostListResponse,
    TrackingAnalyticsPostRow,
    TrackingAnalyticsSourceListResponse,
    TrackingAnalyticsSourceRow,
    TrackingAnalyticsSummaryResponse,
    TrackingAnalyticsTimeseriesResponse,
    TrackingLink,
    TrackingLinkCreateRequest,
    TrackingLinkListResponse,
    TrackingLinkResponse,
    TrackingNetwork,
)


def _frozen(values: dict[str, str]) -> MappingProxyType[str, str]:
    return MappingProxyType(values)


SERVICE_OPERATIONS = MappingProxyType(
    {
        "system": _frozen({"get_open_api": "getOpenApi", "ping": "ping"}),
        "auth": _frozen(
            {
                "forgot_password": "forgotPassword",
                "login": "login",
                "logout": "logout",
                "logout_all": "logoutAll",
                "refresh": "refresh",
                "register": "register",
                "resend_verification": "resendVerification",
                "reset_password": "resetPassword",
                "verify_email": "verifyEmail",
            }
        ),
        "profile": _frozen(
            {
                "change_password": "changePassword",
                "delete_me": "deleteMe",
                "get_me": "getMe",
                "update_me": "updateMe",
            }
        ),
        "sessions": _frozen(
            {
                "get_session": "getSession",
                "list_sessions": "listSessions",
                "revoke_session": "revokeSession",
            }
        ),
        "agency": _frozen(
            {
                "list_agency_clients": "listAgencyClients",
                "invite_agency_client": "inviteAgencyClient",
                "revoke_agency_client": "revokeAgencyClient",
            }
        ),
        "audit": _frozen({"list_audit_events": "listAuditEvents"}),
        "personal_tokens": _frozen(
            {
                "create_personal_token": "createPersonalToken",
                "get_personal_token": "getPersonalToken",
                "list_personal_tokens": "listPersonalTokens",
                "revoke_personal_token": "revokePersonalToken",
                "rotate_personal_token": "rotatePersonalToken",
                "update_personal_token": "updatePersonalToken",
            }
        ),
        "preferences": _frozen(
            {
                "create_content_template": "createContentTemplate",
                "delete_content_template": "deleteContentTemplate",
                "get_content_template": "getContentTemplate",
                "get_signatures": "getSignatures",
                "list_content_templates": "listContentTemplates",
                "replace_signatures": "replaceSignatures",
                "update_content_template": "updateContentTemplate",
            }
        ),
        "networks": _frozen({"get_network": "getNetwork", "list_networks": "listNetworks"}),
        "connections": _frozen(
            {
                "cancel_account_connection": "cancelAccountConnection",
                "confirm_account_connection": "confirmAccountConnection",
                "get_account_connection": "getAccountConnection",
                "start_account_connection": "startAccountConnection",
            }
        ),
        "accounts": _frozen(
            {
                "check_comment_attachment_capabilities": "checkCommentAttachmentCapabilities",
                "disconnect_account": "disconnectAccount",
                "get_account": "getAccount",
                "list_accounts": "listAccounts",
                "verify_account": "verifyAccount",
            }
        ),
        "groups": _frozen(
            {
                "create_group": "createGroup",
                "delete_group": "deleteGroup",
                "get_group": "getGroup",
                "list_groups": "listGroups",
                "replace_group_accounts": "replaceGroupAccounts",
                "update_group": "updateGroup",
            }
        ),
        "media": _frozen(
            {
                "delete_media": "deleteMedia",
                "get_media": "getMedia",
                "get_media_content": "getMediaContent",
                "get_signed_media_content": "getSignedMediaContent",
                "list_media": "listMedia",
                "upload_media": "uploadMedia",
            }
        ),
        "posts": _frozen(
            {
                "check_post_constraints": "checkPostConstraints",
                "create_post_draft": "createPostDraft",
                "delete_post_draft": "deletePostDraft",
                "get_post": "getPost",
                "list_posts": "listPosts",
                "schedule_post": "schedulePost",
                "unschedule_post": "unschedulePost",
                "update_post_draft": "updatePostDraft",
            }
        ),
        "jobs": _frozen(
            {
                "delete_post_everywhere": "deletePostEverywhere",
                "get_publication_job": "getPublicationJob",
                "list_publication_jobs": "listPublicationJobs",
                "publish_post": "publishPost",
                "recover_post_target": "recoverPostTarget",
                "retry_post_targets": "retryPostTargets",
            }
        ),
        "calendar": _frozen(
            {
                "list_calendar_events": "listCalendarEvents",
                "commit_calendar_import": "commitCalendarImport",
                "update_rss_source": "updateRssSource",
                "preview_rss_source": "previewRssSource",
                "pause_rss_source": "pauseRssSource",
                "list_rss_sources": "listRssSources",
                "get_rss_source": "getRssSource",
                "delete_rss_source": "deleteRssSource",
                "create_rss_source": "createRssSource",
                "get_calendar_readiness": "getCalendarReadiness",
                "preview_calendar_import": "previewCalendarImport",
            }
        ),
        "projects": _frozen(
            {
                "archive_project": "archiveProject",
                "attach_project_asset": "attachProjectAsset",
                "create_project": "createProject",
                "get_project": "getProject",
                "list_projects": "listProjects",
                "update_project": "updateProject",
            }
        ),
        "plugin_publications": _frozen(
            {
                "create_plugin_publication_draft": "createPluginPublicationDraft",
                "preflight_plugin_publication": "preflightPluginPublication",
                "publish_plugin_publication": "publishPluginPublication",
                "schedule_plugin_publication": "schedulePluginPublication",
            }
        ),
        "mobile": _frozen(
            {
                "get_mobile_activity": "getMobileActivity",
                "get_mobile_audience": "getMobileAudience",
                "get_mobile_thread": "getMobileThread",
                "list_mobile_comments": "listMobileComments",
                "respond_mobile_thread": "respondMobileThread",
            }
        ),
        "analytics": _frozen(
            {
                "get_analytics_audience": "getAnalyticsAudience",
                "get_analytics_audience_report": "getAnalyticsAudienceReport",
                "get_analytics_networks": "getAnalyticsNetworks",
                "get_analytics_summary": "getAnalyticsSummary",
                "get_analytics_timeseries": "getAnalyticsTimeseries",
                "list_analytics_vk_posts": "listAnalyticsVkPosts",
                "list_analytics_posts": "listAnalyticsPosts",
            }
        ),
        "tracking_links": _frozen(
            {
                "archive": "archiveTrackingLink",
                "create": "createTrackingLink",
                "disable": "disableTrackingLink",
                "get": "getTrackingLink",
                "list": "listTrackingLinks",
            }
        ),
        "tracking_analytics": _frozen(
            {
                "geo": "getTrackingAnalyticsGeo",
                "summary": "getTrackingAnalyticsSummary",
                "timeseries": "getTrackingAnalyticsTimeseries",
                "links": "listTrackingAnalyticsLinks",
                "posts": "listTrackingAnalyticsPosts",
                "sources": "listTrackingAnalyticsSources",
            }
        ),
        "webhooks": _frozen(
            {
                "create_webhook": "createWebhook",
                "delete_webhook": "deleteWebhook",
                "get_webhook": "getWebhook",
                "get_webhook_delivery": "getWebhookDelivery",
                "list_webhook_deliveries": "listWebhookDeliveries",
                "list_webhooks": "listWebhooks",
                "retry_webhook_delivery": "retryWebhookDelivery",
                "rotate_webhook_secret": "rotateWebhookSecret",
                "test_webhook": "testWebhook",
                "update_webhook": "updateWebhook",
            }
        ),
    }
)


class _SyncService:
    def __init__(self, client: VediSMMClient, operations: MappingProxyType[str, str]) -> None:
        self._client = client
        self._operations = operations

    def __getattr__(self, name: str) -> Callable[..., ApiResult[Any]]:
        operation = self._operations.get(name)
        if operation is None:
            raise AttributeError(name)
        operation_id = cast(OperationId, operation)

        def invoke(**kwargs: Any) -> ApiResult[Any]:
            return self._client.call(operation_id, **kwargs)

        invoke.__name__ = name
        invoke.__qualname__ = f"{type(self).__name__}.{name}"
        return invoke

    def __dir__(self) -> list[str]:
        return sorted(set(super().__dir__()) | set(self._operations))


class _AsyncService:
    def __init__(self, client: AsyncVediSMMClient, operations: MappingProxyType[str, str]) -> None:
        self._client = client
        self._operations = operations

    def __getattr__(self, name: str) -> Callable[..., Any]:
        operation = self._operations.get(name)
        if operation is None:
            raise AttributeError(name)
        operation_id = cast(OperationId, operation)

        async def invoke(**kwargs: Any) -> ApiResult[Any]:
            return await self._client.call(operation_id, **kwargs)

        invoke.__name__ = name
        invoke.__qualname__ = f"{type(self).__name__}.{name}"
        return invoke

    def __dir__(self) -> list[str]:
        return sorted(set(super().__dir__()) | set(self._operations))


class _TrackingLinksService(_SyncService):
    def create(
        self,
        request: TrackingLinkCreateRequest,
        *,
        idempotency_key: str,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ApiResult[TrackingLinkResponse]:
        return cast(
            ApiResult[TrackingLinkResponse],
            self._client.call(
                "createTrackingLink",
                json=dict(request),
                idempotency_key=idempotency_key,
                headers=headers,
                timeout=timeout,
            ),
        )

    def list(
        self,
        *,
        cursor: str | None = None,
        limit: int | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ApiResult[TrackingLinkListResponse]:
        return cast(
            ApiResult[TrackingLinkListResponse],
            self._client.call(
                "listTrackingLinks",
                query=_page_query(cursor=cursor, limit=limit),
                headers=headers,
                timeout=timeout,
            ),
        )

    def iterate(
        self,
        *,
        cursor: str | None = None,
        limit: int | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> Iterator[TrackingLink]:
        return cast(
            Iterator[TrackingLink],
            paginate(
                self._client,
                "listTrackingLinks",
                query=_page_query(cursor=cursor, limit=limit),
                headers=headers,
                timeout=timeout,
            ),
        )

    def get(
        self,
        id: int,
        *,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ApiResult[TrackingLinkResponse]:
        return cast(
            ApiResult[TrackingLinkResponse],
            self._client.call("getTrackingLink", path={"id": id}, headers=headers, timeout=timeout),
        )

    def disable(
        self,
        id: int,
        *,
        if_match: str,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ApiResult[TrackingLinkResponse]:
        return cast(
            ApiResult[TrackingLinkResponse],
            self._client.call(
                "disableTrackingLink",
                path={"id": id},
                if_match=if_match,
                headers=headers,
                timeout=timeout,
            ),
        )

    def archive(
        self,
        id: int,
        *,
        if_match: str,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ApiResult[TrackingLinkResponse]:
        return cast(
            ApiResult[TrackingLinkResponse],
            self._client.call(
                "archiveTrackingLink",
                path={"id": id},
                if_match=if_match,
                headers=headers,
                timeout=timeout,
            ),
        )


class _AsyncTrackingLinksService(_AsyncService):
    async def create(
        self,
        request: TrackingLinkCreateRequest,
        *,
        idempotency_key: str,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ApiResult[TrackingLinkResponse]:
        return cast(
            ApiResult[TrackingLinkResponse],
            await self._client.call(
                "createTrackingLink",
                json=dict(request),
                idempotency_key=idempotency_key,
                headers=headers,
                timeout=timeout,
            ),
        )

    async def list(
        self,
        *,
        cursor: str | None = None,
        limit: int | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ApiResult[TrackingLinkListResponse]:
        return cast(
            ApiResult[TrackingLinkListResponse],
            await self._client.call(
                "listTrackingLinks",
                query=_page_query(cursor=cursor, limit=limit),
                headers=headers,
                timeout=timeout,
            ),
        )

    def iterate(
        self,
        *,
        cursor: str | None = None,
        limit: int | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> AsyncIterator[TrackingLink]:
        return cast(
            AsyncIterator[TrackingLink],
            paginate_async(
                self._client,
                "listTrackingLinks",
                query=_page_query(cursor=cursor, limit=limit),
                headers=headers,
                timeout=timeout,
            ),
        )

    async def get(
        self,
        id: int,
        *,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ApiResult[TrackingLinkResponse]:
        return cast(
            ApiResult[TrackingLinkResponse],
            await self._client.call(
                "getTrackingLink", path={"id": id}, headers=headers, timeout=timeout
            ),
        )

    async def disable(
        self,
        id: int,
        *,
        if_match: str,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ApiResult[TrackingLinkResponse]:
        return cast(
            ApiResult[TrackingLinkResponse],
            await self._client.call(
                "disableTrackingLink",
                path={"id": id},
                if_match=if_match,
                headers=headers,
                timeout=timeout,
            ),
        )

    async def archive(
        self,
        id: int,
        *,
        if_match: str,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ApiResult[TrackingLinkResponse]:
        return cast(
            ApiResult[TrackingLinkResponse],
            await self._client.call(
                "archiveTrackingLink",
                path={"id": id},
                if_match=if_match,
                headers=headers,
                timeout=timeout,
            ),
        )


def _page_query(*, cursor: str | None = None, limit: int | None = None) -> dict[str, Any]:
    query: dict[str, Any] = {}
    if cursor is not None:
        query["cursor"] = cursor
    if limit is not None:
        query["limit"] = limit
    return query


def _tracking_query(
    from_date: str,
    to_date: str,
    *,
    link_id: int | None = None,
    post_id: int | None = None,
    network: TrackingNetwork | None = None,
    cursor: str | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    query = {"from": from_date, "to": to_date}
    for name, value in (
        ("link_id", link_id),
        ("post_id", post_id),
        ("network", network),
        ("cursor", cursor),
        ("limit", limit),
    ):
        if value is not None:
            query[name] = value
    return query


class _TrackingAnalyticsService(_SyncService):
    def _call(
        self,
        operation_id: OperationId,
        *,
        from_date: str,
        to_date: str,
        link_id: int | None = None,
        post_id: int | None = None,
        network: TrackingNetwork | None = None,
        cursor: str | None = None,
        limit: int | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ApiResult[Any]:
        return self._client.call(
            operation_id,
            query=_tracking_query(
                from_date,
                to_date,
                link_id=link_id,
                post_id=post_id,
                network=network,
                cursor=cursor,
                limit=limit,
            ),
            headers=headers,
            timeout=timeout,
        )

    def summary(self, **kwargs: Any) -> ApiResult[TrackingAnalyticsSummaryResponse]:
        return cast(
            ApiResult[TrackingAnalyticsSummaryResponse],
            self._call("getTrackingAnalyticsSummary", **kwargs),
        )

    def timeseries(self, **kwargs: Any) -> ApiResult[TrackingAnalyticsTimeseriesResponse]:
        return cast(
            ApiResult[TrackingAnalyticsTimeseriesResponse],
            self._call("getTrackingAnalyticsTimeseries", **kwargs),
        )

    def links(self, **kwargs: Any) -> ApiResult[TrackingAnalyticsLinkListResponse]:
        return cast(
            ApiResult[TrackingAnalyticsLinkListResponse],
            self._call("listTrackingAnalyticsLinks", **kwargs),
        )

    def posts(self, **kwargs: Any) -> ApiResult[TrackingAnalyticsPostListResponse]:
        return cast(
            ApiResult[TrackingAnalyticsPostListResponse],
            self._call("listTrackingAnalyticsPosts", **kwargs),
        )

    def sources(self, **kwargs: Any) -> ApiResult[TrackingAnalyticsSourceListResponse]:
        return cast(
            ApiResult[TrackingAnalyticsSourceListResponse],
            self._call("listTrackingAnalyticsSources", **kwargs),
        )

    def geo(self, **kwargs: Any) -> ApiResult[TrackingAnalyticsGeoResponse]:
        return cast(
            ApiResult[TrackingAnalyticsGeoResponse], self._call("getTrackingAnalyticsGeo", **kwargs)
        )

    def iter_links(self, **kwargs: Any) -> Iterator[TrackingAnalyticsLinkRow]:
        query, options = _analytics_iteration_arguments(kwargs)
        return cast(
            Iterator[TrackingAnalyticsLinkRow],
            paginate(self._client, "listTrackingAnalyticsLinks", query=query, **options),
        )

    def iter_posts(self, **kwargs: Any) -> Iterator[TrackingAnalyticsPostRow]:
        query, options = _analytics_iteration_arguments(kwargs)
        return cast(
            Iterator[TrackingAnalyticsPostRow],
            paginate(self._client, "listTrackingAnalyticsPosts", query=query, **options),
        )

    def iter_sources(self, **kwargs: Any) -> Iterator[TrackingAnalyticsSourceRow]:
        query, options = _analytics_iteration_arguments(kwargs)
        return cast(
            Iterator[TrackingAnalyticsSourceRow],
            paginate(self._client, "listTrackingAnalyticsSources", query=query, **options),
        )


class _AsyncTrackingAnalyticsService(_AsyncService):
    async def _call(
        self,
        operation_id: OperationId,
        *,
        from_date: str,
        to_date: str,
        link_id: int | None = None,
        post_id: int | None = None,
        network: TrackingNetwork | None = None,
        cursor: str | None = None,
        limit: int | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ApiResult[Any]:
        return await self._client.call(
            operation_id,
            query=_tracking_query(
                from_date,
                to_date,
                link_id=link_id,
                post_id=post_id,
                network=network,
                cursor=cursor,
                limit=limit,
            ),
            headers=headers,
            timeout=timeout,
        )

    async def summary(self, **kwargs: Any) -> ApiResult[TrackingAnalyticsSummaryResponse]:
        return cast(
            ApiResult[TrackingAnalyticsSummaryResponse],
            await self._call("getTrackingAnalyticsSummary", **kwargs),
        )

    async def timeseries(self, **kwargs: Any) -> ApiResult[TrackingAnalyticsTimeseriesResponse]:
        return cast(
            ApiResult[TrackingAnalyticsTimeseriesResponse],
            await self._call("getTrackingAnalyticsTimeseries", **kwargs),
        )

    async def links(self, **kwargs: Any) -> ApiResult[TrackingAnalyticsLinkListResponse]:
        return cast(
            ApiResult[TrackingAnalyticsLinkListResponse],
            await self._call("listTrackingAnalyticsLinks", **kwargs),
        )

    async def posts(self, **kwargs: Any) -> ApiResult[TrackingAnalyticsPostListResponse]:
        return cast(
            ApiResult[TrackingAnalyticsPostListResponse],
            await self._call("listTrackingAnalyticsPosts", **kwargs),
        )

    async def sources(self, **kwargs: Any) -> ApiResult[TrackingAnalyticsSourceListResponse]:
        return cast(
            ApiResult[TrackingAnalyticsSourceListResponse],
            await self._call("listTrackingAnalyticsSources", **kwargs),
        )

    async def geo(self, **kwargs: Any) -> ApiResult[TrackingAnalyticsGeoResponse]:
        return cast(
            ApiResult[TrackingAnalyticsGeoResponse],
            await self._call("getTrackingAnalyticsGeo", **kwargs),
        )

    def iter_links(self, **kwargs: Any) -> AsyncIterator[TrackingAnalyticsLinkRow]:
        query, options = _analytics_iteration_arguments(kwargs)
        return cast(
            AsyncIterator[TrackingAnalyticsLinkRow],
            paginate_async(self._client, "listTrackingAnalyticsLinks", query=query, **options),
        )

    def iter_posts(self, **kwargs: Any) -> AsyncIterator[TrackingAnalyticsPostRow]:
        query, options = _analytics_iteration_arguments(kwargs)
        return cast(
            AsyncIterator[TrackingAnalyticsPostRow],
            paginate_async(self._client, "listTrackingAnalyticsPosts", query=query, **options),
        )

    def iter_sources(self, **kwargs: Any) -> AsyncIterator[TrackingAnalyticsSourceRow]:
        query, options = _analytics_iteration_arguments(kwargs)
        return cast(
            AsyncIterator[TrackingAnalyticsSourceRow],
            paginate_async(self._client, "listTrackingAnalyticsSources", query=query, **options),
        )


def _analytics_iteration_arguments(
    kwargs: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    values = dict(kwargs)
    headers = values.pop("headers", None)
    timeout = values.pop("timeout", None)
    from_date = cast(str, values.pop("from_date"))
    to_date = cast(str, values.pop("to_date"))
    query = _tracking_query(from_date, to_date, **values)
    return query, {"headers": headers, "timeout": timeout}


class VediSMM(VediSMMClient):
    system: _SyncService
    auth: _SyncService
    profile: _SyncService
    sessions: _SyncService
    audit: _SyncService
    personal_tokens: _SyncService
    preferences: _SyncService
    networks: _SyncService
    connections: _SyncService
    accounts: _SyncService
    groups: _SyncService
    media: _SyncService
    posts: _SyncService
    jobs: _SyncService
    calendar: _SyncService
    analytics: _SyncService
    mobile: _SyncService
    tracking_links: _TrackingLinksService
    tracking_analytics: _TrackingAnalyticsService
    webhooks: _SyncService

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        for name, operations in SERVICE_OPERATIONS.items():
            if name == "tracking_links":
                service = _TrackingLinksService(self, operations)
            elif name == "tracking_analytics":
                service = _TrackingAnalyticsService(self, operations)
            else:
                service = _SyncService(self, operations)
            setattr(self, name, service)


class AsyncVediSMM(AsyncVediSMMClient):
    system: _AsyncService
    auth: _AsyncService
    profile: _AsyncService
    sessions: _AsyncService
    audit: _AsyncService
    personal_tokens: _AsyncService
    preferences: _AsyncService
    networks: _AsyncService
    connections: _AsyncService
    accounts: _AsyncService
    groups: _AsyncService
    media: _AsyncService
    posts: _AsyncService
    jobs: _AsyncService
    calendar: _AsyncService
    analytics: _AsyncService
    mobile: _AsyncService
    tracking_links: _AsyncTrackingLinksService
    tracking_analytics: _AsyncTrackingAnalyticsService
    webhooks: _AsyncService

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        for name, operations in SERVICE_OPERATIONS.items():
            if name == "tracking_links":
                service = _AsyncTrackingLinksService(self, operations)
            elif name == "tracking_analytics":
                service = _AsyncTrackingAnalyticsService(self, operations)
            else:
                service = _AsyncService(self, operations)
            setattr(self, name, service)
