# VediSMM SDK for Python

[Русская версия](README.ru.md) · [API documentation](https://vedismm.ru/docs/api) · [Detailed guide](docs/en/guide.md)

Official typed Python SDK for all 119 operations of the user-facing VediSMM API v1. It provides synchronous and asynchronous clients, named domain services, immutable tracking links, click analytics, cursor pagination, publication-job waiting, media streaming, idempotency helpers, and constant-time webhook verification.

- Python 3.9–3.13
- sync and native async transports powered by `httpx`
- no administrative API surface
- package version `0.10.0` (pre-1.0)

## Installation

The first release is distributed from an immutable GitHub tag while the package registry remains intentionally unused:

```bash
python -m pip install "vedismm @ git+https://github.com/VediSMM/sdk-python.git@v0.10.0"
```

## Quick start

Keep credentials outside source control:

```python
import os

from vedismm import VediSMM

with VediSMM(access_token=os.environ["VEDISMM_TOKEN"]) as sdk:
    result = sdk.profile.get_me()
    print(result.data["data"]["id"], result.request_id)
```

The asynchronous API mirrors the synchronous one:

```python
import os

from vedismm import AsyncVediSMM

async with AsyncVediSMM(access_token=os.environ["VEDISMM_TOKEN"]) as sdk:
    result = await sdk.accounts.list_accounts(query={"limit": 50})
```

Public operations such as `sdk.system.ping()` work without a token. The SDK resolves and sends a token only for operations that require authentication.

## Complete API surface

The services are `system`, `auth`, `profile`, `sessions`, `audit`, `personal_tokens`, `preferences`, `networks`, `connections`, `accounts`, `groups`, `media`, `posts`, `jobs`, `calendar`, `projects`, `plugin_publications`, `analytics`, `tracking_links`, `tracking_analytics`, and `webhooks`. Every canonical API operation belongs to exactly one named snake_case method; CI enforces exact 119/119 coverage.

All service methods accept the transport arguments they need: `path`, `query`, `json`, `content`, `files`, `headers`, `idempotency_key`, `if_match`, and `timeout`. The low-level `call(operation_id, ...)` method remains available for generic tooling.

## Tracking links and analytics

Create an immutable destination with a stable idempotency key. Lifecycle mutations require the current strong ETag; there is intentionally no update method:

```python
created = sdk.tracking_links.create(
    {"destination_url": "https://example.com/article"},
    idempotency_key="campaign-2026-08-13",
)
if created.etag is None:
    raise RuntimeError("tracking response is missing ETag")
sdk.tracking_links.disable(created.data["data"]["id"], if_match=created.etag)
```

`tracking_analytics` exposes `summary`, `timeseries`, `links`, `posts`, `sources`, and `geo`. Use `iter_links`, `iter_posts`, and `iter_sources` for cursor traversal. Request networks are restricted to canonical `TrackingNetwork` values, while response network strings remain open for forward compatibility. Geo responses contain country totals and coarse city GeoJSON points; nullable link/post/target/title/timestamp fields remain `None`. Timeseries `date` is always present.

Post tracking is opt-in. `PostTrackingRequestOptions` nests a `TrackingSettings` object with both `shorten_links` and `add_source`; when post options are omitted, the API normalizes both defaults to `false`. The SDK does not mutate the submitted post body.

## Errors

Catch the narrowest useful error type:

```python
from vedismm import ApiError, RateLimitError

try:
    sdk.posts.get_post(path={"id": post_id})
except RateLimitError as error:
    print(error.retry_after, error.request_id)
except ApiError as error:
    print(error.status, error.code, error.detail, error.request_id)
```

The hierarchy distinguishes configuration, transport, timeout, redirect, decoding, rate-limit, precondition, and general API failures. Tokens and secret-shaped response fields are redacted from error messages.

## Safety defaults

- HTTPS is required except for explicit localhost test URLs.
- Redirects are rejected, preventing credentials from crossing origins.
- Retries are bounded and apply only to safe methods or requests with a stable idempotency key.
- Success and error bodies have configurable size limits.
- Injected `httpx` clients remain owned by the caller; SDK-created clients are closed by the SDK.
- Webhook verification signs exact raw body bytes, uses constant-time comparison, checks timestamp tolerance, and supports atomic replay claims.

See the [English guide](docs/en/guide.md) or [Russian guide](docs/ru/guide.md) for pagination, ETags, uploads, streaming, jobs, webhooks, and advanced configuration. Security issues must be reported according to [SECURITY.md](SECURITY.md), not through a public issue.

## License

MIT. See [LICENSE](LICENSE).

## Photo layout for VK community posts

For a regular VK community post with 2–10 photos and no other media, send `vk_photo_layout` alongside `media_ids`. Use `"grid"` for a grid or `"carousel"` for the default carousel. Omit the field on PATCH to keep the saved choice. This setting has no effect on stories, personal pages or other networks.

## Photos in a VK first comment

Upload JPEG or PNG images with the media upload operation. Pass up to ten media IDs in `first_comment_media_ids` in the JSON body for creating or updating a draft. Use `media_ids` for the post body. Select at least one VK wall destination with native photo upload available and optionally set `first_comment`. VK may process photos during upload. Other eligible destinations receive the text comment. For an update, an empty list clears the images and omission preserves them.

To retain original bytes and metadata in VediSMM storage, set the text multipart field `preserve_original` to `true`.

In `files`, use `"preserve_original": (None, "true")` alongside the actual file so HTTPX writes a text part.

## Agency clients

The agency service exposes `listAgencyClients`, `inviteAgencyClient` and `revokeAgencyClient` using `agency:read` / `agency:write`. Clients confirm invitations in the web dashboard.

## Share a VK community post to stories

Send `{"account_ids":[42],"content":"News","vk_story":true}` to `POST /posts/constraints` before creating a draft. Replace 42 with a connected VK community account ID. The same optional top-level boolean works for creating or updating a post and for plugin drafts. It defaults to false. On PATCH, omit it to preserve the choice or send false to clear it. Review `options.vk_story` on a post and `vk_story` in preflight before confirming.

After each successful community wall post, a separate story links to that post. It uses the first photo or MP4 attachment, or a text card if there is no media. This includes scheduled posts. Check the story separately if it fails. Do not republish the wall post. Personal pages and standalone stories are excluded.

Use `comments_disabled_for` with `["vk","ok"]` to close comments on selected networks. Omit the first comment there. For a VK carousel, `vk_photo_crops` takes one rectangle per selected photo, for example `[{"media_id":31,"x":0,"y":0,"width":10000,"height":8000}]`. Coordinates start at the top left, in ten-thousandths of each original dimension. Send [] on PATCH to reset either list.

[All 119 operations, parameters, permissions and responses](https://vedismm.ru/docs/api) include VK post analytics and mobile activity, comments, thread details and replies.

## VK community message button

Send `"vk_message_button": true` at the top level of a constraint check or draft request. Connect a community via VK ID, enable its messages and attach 1–10 photos without video. The button opens the chat of the publishing community. Check `options.vk_message_button` in the post response and `vk_message_button` at preflight. Omit the field on PATCH to keep the choice or send `false` to disable it. Obtain fresh approval after changes.

## Request limits

Authenticated requests send `sdk-python` in `X-VediSMM-Client`. API, MCP, SDK and plugin requests share a per-user quota. On HTTP 429, wait for the number of seconds in `Retry-After`. Check usage in the [dashboard](https://vedismm.ru/app/api).

## Audience report

Use `get_analytics_audience_report` under analytics with `analytics:read`. Example request `GET /api/v1/analytics/audience-report?days=30&limit=20&page=1`. Optionally filter by `network` and `account_id`. Read today's UTC totals from `data.overview` and `groups`, latest account readings from `rows` and 7, 30 or 90 days of history including both boundaries from `series`. While `has_more` is true, increment `page` for more accounts. Never sum page summaries. `null` means unavailable. Changes over 1, 7 and 30 days compare objects measured on both dates.

Use `/analytics/audience-report` for integrations. The `/mobile/audience` endpoint requires a mobile app session.
