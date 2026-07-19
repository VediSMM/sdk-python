from __future__ import annotations

from types import MappingProxyType
from typing import Any, Callable, cast

from .client import AsyncVediSMMClient, VediSMMClient
from .operations import OperationId
from .types import ApiResult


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
                "retry_post_targets": "retryPostTargets",
            }
        ),
        "calendar": _frozen({"list_calendar_events": "listCalendarEvents"}),
        "analytics": _frozen(
            {
                "get_analytics_audience": "getAnalyticsAudience",
                "get_analytics_networks": "getAnalyticsNetworks",
                "get_analytics_summary": "getAnalyticsSummary",
                "get_analytics_timeseries": "getAnalyticsTimeseries",
                "list_analytics_posts": "listAnalyticsPosts",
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
    webhooks: _SyncService

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        for name, operations in SERVICE_OPERATIONS.items():
            setattr(self, name, _SyncService(self, operations))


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
    webhooks: _AsyncService

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        for name, operations in SERVICE_OPERATIONS.items():
            setattr(self, name, _AsyncService(self, operations))
