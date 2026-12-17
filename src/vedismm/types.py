from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Generic, Literal, Optional, TypeVar, Union

try:
    from typing import TypedDict
except ImportError:  # pragma: no cover - Python 3.7 compatibility for type tooling
    from typing_extensions import TypedDict

JSONPrimitive = Union[str, int, float, bool, None]
JSONValue = Union[JSONPrimitive, list["JSONValue"], dict[str, "JSONValue"]]
T = TypeVar("T")

TrackingNetwork = Literal[
    "vk",
    "ok",
    "telegram",
    "instagram",
    "facebook",
    "x",
    "tumblr",
    "dzen",
    "pinterest",
    "linkedin",
    "mastodon",
    "bluesky",
    "discord",
    "threads",
    "reddit",
    "max",
    "youtube",
    "rutube",
    "tiktok",
]
TrackingSourceType = Literal[
    "referer",
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
]


class TrackingSettings(TypedDict):
    shorten_links: bool
    add_source: bool


class PostTrackingRequestOptions(TypedDict):
    tracking: TrackingSettings


VkPhotoLayout = Literal["carousel", "grid"]
_NullableLink = Optional[str]  # Evaluated by typing.get_type_hints on Python 3.9.


class VkPhotoCrop(TypedDict):
    media_id: int
    x: int
    y: int
    width: int
    height: int


class _PostFields(TypedDict, total=False):
    content: str
    link: _NullableLink
    account_ids: list[int]
    group_ids: list[int]
    media_ids: list[int]
    vk_photo_layout: VkPhotoLayout
    vk_story: bool
    vk_message_button: bool
    vk_photo_crops: list[VkPhotoCrop]
    comments_disabled_for: list[Literal["vk", "ok"]]
    content_overrides: dict[str, str]
    append_signature: bool
    first_comment: str
    first_comment_attachment_mode: Literal["photo", "document"]
    first_comment_media_ids: list[int]


class PostConstraintRequest(_PostFields, total=False):
    format: Literal["post", "story"]


class _DraftFields(_PostFields, total=False):
    title: str
    options: PostTrackingRequestOptions


class PostCreateRequest(_DraftFields, total=False):
    format: Literal["post", "story"]


class PostUpdateRequest(PostCreateRequest):
    """Omit vk_photo_layout on PATCH to keep the current layout."""


class PluginDraftRequest(_DraftFields):
    project_id: str


class TrackingLinkCreateRequest(TypedDict):
    destination_url: str


class TrackingLink(TypedDict):
    id: int
    code: str
    short_url: str
    destination_url: str
    version: int
    disabled_at: str | None
    archived_at: str | None
    created_at: str | None
    updated_at: str | None


TrackingAnalyticsFilter = TypedDict(
    "TrackingAnalyticsFilter",
    {
        "from": str,
        "to": str,
        "link_id": Optional[int],
        "post_id": Optional[int],
        "network": Optional[str],
    },
)


class CursorMeta(TypedDict):
    next_cursor: str | None
    has_more: bool
    limit: int


class TrackingAnalyticsResourceMeta(TypedDict):
    filter: TrackingAnalyticsFilter


class TrackingAnalyticsPageMeta(TrackingAnalyticsResourceMeta, CursorMeta):
    pass


class TrackingAnalyticsMetrics(TypedDict):
    human_clicks: int
    unique_visitors: int
    unknown_bot_clicks: int
    known_bot_clicks: int


class TrackingAnalyticsSummary(TrackingAnalyticsMetrics):
    pass


class TrackingAnalyticsTimeseriesRow(TrackingAnalyticsMetrics):
    date: str


class TrackingAnalyticsLinkRow(TrackingAnalyticsMetrics):
    link_id: int
    code: str
    post_id: int | None
    post_target_id: int | None
    network: str


class TrackingAnalyticsPostRow(TrackingAnalyticsMetrics):
    post_id: int
    post_target_id: int | None
    title: str | None
    network: str


class TrackingAnalyticsSourceRow(TrackingAnalyticsMetrics):
    source_type: TrackingSourceType
    value: str


class TrackingGeoCountry(TypedDict):
    country_code: str
    human_clicks: int


class TrackingGeoFeatureProperties(TypedDict):
    country_code: str
    region_name: str
    city_name: str
    human_clicks: int


class TrackingGeoPoint(TypedDict):
    type: Literal["Point"]
    coordinates: list[float]


class TrackingGeoFeature(TypedDict):
    type: Literal["Feature"]
    geometry: TrackingGeoPoint
    properties: TrackingGeoFeatureProperties


class TrackingGeoFeatureCollection(TypedDict):
    type: Literal["FeatureCollection"]
    features: list[TrackingGeoFeature]


class TrackingAnalyticsGeo(TypedDict):
    countries: list[TrackingGeoCountry]
    cities: TrackingGeoFeatureCollection


class TrackingLinkResponse(TypedDict):
    data: TrackingLink


class TrackingLinkListResponse(TypedDict):
    data: list[TrackingLink]
    meta: CursorMeta


class TrackingAnalyticsSummaryResponse(TypedDict):
    data: TrackingAnalyticsSummary
    meta: TrackingAnalyticsResourceMeta


class TrackingAnalyticsTimeseriesResponse(TypedDict):
    data: list[TrackingAnalyticsTimeseriesRow]
    meta: TrackingAnalyticsResourceMeta


class TrackingAnalyticsLinkListResponse(TypedDict):
    data: list[TrackingAnalyticsLinkRow]
    meta: TrackingAnalyticsPageMeta


class TrackingAnalyticsPostListResponse(TypedDict):
    data: list[TrackingAnalyticsPostRow]
    meta: TrackingAnalyticsPageMeta


class TrackingAnalyticsSourceListResponse(TypedDict):
    data: list[TrackingAnalyticsSourceRow]
    meta: TrackingAnalyticsPageMeta


class TrackingAnalyticsGeoResponse(TypedDict):
    data: TrackingAnalyticsGeo
    meta: TrackingAnalyticsResourceMeta


@dataclass(frozen=True)
class ApiResult(Generic[T]):
    data: T
    status_code: int
    headers: Mapping[str, str]
    request_id: str | None = None
    etag: str | None = None
