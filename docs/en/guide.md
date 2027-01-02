# VediSMM Python SDK guide

This guide covers the official `vedismm` package version `0.11.0` and the user-facing API v1. The canonical request and response schemas are published in the [API documentation](https://vedismm.ru/docs/api).

## Installation

Use Python 3.9–3.13 and install the immutable source tag:

```bash
python -m pip install "vedismm @ git+https://github.com/VediSMM/sdk-python.git@v0.11.0"
```

Pin the tag in applications. Do not install from a moving branch.

## Authentication and lifecycle

Pass a token string or a zero-argument provider. Providers are useful when your application rotates credentials:

```python
import os

from vedismm import VediSMM

sdk = VediSMM(access_token=lambda: os.environ["VEDISMM_TOKEN"])
try:
    profile = sdk.profile.get_me().data["data"]
finally:
    sdk.close()
```

Prefer `with VediSMM(...)` and `async with AsyncVediSMM(...)`. If you inject an `httpx.Client` or `httpx.AsyncClient`, you retain ownership and must close it yourself. Public operations do not invoke the token provider.

Authenticated calls send the same in-memory credential through both
`Authorization: Bearer` and the SDK-managed `X-API-Token` proxy fallback. The
API gives `Authorization` priority. The default `Accept-Encoding: identity`
avoids malformed compression metadata seen on the production edge; set a
different encoding explicitly only when the intermediary is known to support it.

The production base URL is `https://vedismm.ru/api/v1`. A custom base URL must use HTTPS; HTTP is accepted only for `localhost`, `127.0.0.1`, or `::1` test servers.

## Named services and call arguments

All 126 operations are exposed through 23 services. Method names are stable snake_case translations of the canonical operation IDs. For example:

```python
created = sdk.posts.create_post_draft(
    idempotency_key="draft-2026-07-19-0001",
    json={"content": "Hello", "account_ids": [42]},
)
post_id = created.data["data"]["id"]

post = sdk.posts.get_post(path={"id": post_id})
```

Transport arguments are keyword-only:

- `path`: values for placeholders such as `id`; values are percent-encoded.
- `query`: strings, numbers, booleans, `None`, or sequences; repeated values become repeated query keys.
- `json`, `content`, `files`: mutually exclusive request body forms.
- `headers`: additional non-protected headers. Authentication, host, content length, idempotency, and ETag headers cannot be overridden through this mapping.
- `idempotency_key`: the stable key for an idempotent mutation.
- `if_match`: the current strong ETag for optimistic concurrency.
- `timeout`: positive per-call timeout in seconds.

Generic tools may call `sdk.call("getMe")`. Application code should prefer named services so operation ownership is visible in code completion.

## Photo layout for VK community posts

For a regular VK community post with 2–10 photos and no other media, send `vk_photo_layout` alongside `media_ids`. Use `"grid"` for a grid or `"carousel"` for the default carousel. Omit the field on PATCH to keep the saved choice. This setting has no effect on stories, personal pages or other networks.

Use a connected community account ID and the IDs of two uploaded photos. The example checks the constraints and saves a draft without publishing it.

```python
from vedismm import PostConstraintRequest, new_idempotency_key

photos: PostConstraintRequest = {
    "account_ids": [42],
    "media_ids": [31, 32],
    "vk_photo_layout": "grid",
}
sdk.posts.check_post_constraints(json=photos)
saved = sdk.posts.create_post_draft(json=photos, idempotency_key=new_idempotency_key())
print(saved.data["data"]["options"]["vk_photo_layout"])
```

Use `update_post_draft` with the current ETag and `{"vk_photo_layout": "carousel"}` to switch back. For `create_plugin_publication_draft`, add `project_id` to the request. The saved post returns `data.options.vk_photo_layout`. Review `data.vk_photo_layout` in the response from `preflight_plugin_publication` before approving the publication.

## Tracking links

`tracking_links` covers the immutable lifecycle: `create`, `list`, `iterate`, `get`, `disable`, and `archive`. Destination updates are intentionally absent; create another link for another destination.

```python
created = sdk.tracking_links.create(
    {"destination_url": "https://example.com/a?utm_source=kept#fragment"},
    idempotency_key="tracking-create-1",
)
link = created.data["data"]

current = sdk.tracking_links.get(link["id"])
if current.etag is None:
    raise RuntimeError("tracking response is missing ETag")
sdk.tracking_links.archive(link["id"], if_match=current.etag)

for active_link in sdk.tracking_links.iterate(limit=50):
    print(active_link["short_url"])
```

`idempotency_key` on `create` and `if_match` on `disable`/`archive` are required keyword-only arguments. `headers` and `timeout` remain optional keyword-only call controls. `list` and `iterate` use the existing opaque cursor convention and never interpret cursor contents.

## Tracking analytics

`tracking_analytics` has six endpoints: `summary`, `timeseries`, `links`, `posts`, `sources`, and `geo`. Each call requires inclusive `from_date`/`to_date` UTC calendar dates; the API accepts at most 366 days. Optional `link_id`, `post_id`, and strict `TrackingNetwork` filters are keyword-only. List endpoints additionally accept `cursor` and `limit`; `iter_links`, `iter_posts`, and `iter_sources` preserve every filter while following only `meta.next_cursor`.

```python
summary = sdk.tracking_analytics.summary(
    from_date="2026-08-01",
    to_date="2026-08-13",
    network="telegram",
)
geo = sdk.tracking_analytics.geo(
    from_date="2026-08-01",
    to_date="2026-08-13",
)
```

Request network values are a closed canonical literal set. Response `network` fields are plain strings so a newly enabled server network remains decodable. Link/post/target/title and timestamp fields follow the contract's explicit nullability.

Geo countries are available from the first human click. Cities appear only at the server privacy threshold and use a local GeoJSON `FeatureCollection` of `Point` coordinates in `[longitude, latitude]` order, rounded by the API to 0.1°. The SDK performs no remote geolocation and exposes no IP, user agent, visitor fingerprint, or tile URL.

Post tracking remains opt-in. A typed post option has the nested shape below; omitting the post `options` makes the API return canonical `false`/`false` defaults without changing stored author content:

```python
tracking_options: PostTrackingRequestOptions = {
    "tracking": {"shorten_links": False, "add_source": False}
}
```

The SDK sends this mapping as supplied and does not inject defaults into request bodies.

## Idempotency and retries

Generate a UUID v4 when a business-specific key is not available:

```python
from vedismm import new_idempotency_key

key = new_idempotency_key()
result = sdk.jobs.publish_post(
    path={"id": post_id},
    idempotency_key=key,
    json={},
)
```

Reuse a key only for the exact same semantic request. The SDK retries only `GET`, `PUT`, and `DELETE`, or a request that carries the same non-empty idempotency key. Multipart uploads are not retried automatically because their streams may not be rewindable. Retry count and backoff are bounded; `Retry-After` is honored up to 30 seconds.

## ETags

Read `result.etag` and send it back with a mutation that requires `If-Match`:

```python
current = sdk.groups.get_group(path={"group_id": group_id})
updated = sdk.groups.update_group(
    path={"group_id": group_id},
    if_match=current.etag,
    json={"name": "Editorial"},
)
```

A stale value raises `PreconditionFailedError`. Fetch the current resource and reapply the user's intent instead of blindly resubmitting stale data.

## Cursor pagination

The helper follows `meta.next_cursor`, rejects invalid pages, and detects cursor loops:

```python
from vedismm import paginate

for account in paginate(sdk, "listAccounts", query={"limit": 50}):
    print(account["id"])
```

Use `paginate_async` with `AsyncVediSMM`. Stopping iteration stops further requests; no background worker remains active.

## Publication jobs

Publishing returns a durable job. Poll it with a finite timeout:

```python
from vedismm import wait_for_job

accepted = sdk.jobs.publish_post(
    path={"id": post_id},
    idempotency_key=new_idempotency_key(),
    json={},
)
job = wait_for_job(sdk, accepted.data["data"]["id"], timeout=120, interval=1)
```

Terminal failure or cancellation raises `JobFailedError`; expiration raises the SDK `TimeoutError`. The async equivalent is `wait_for_job_async`.

## Media upload and streaming download

`files` follows the `httpx` multipart format:

```python
with open("image.jpg", "rb") as image:
    uploaded = sdk.media.upload_media(
        files={"file": ("image.jpg", image, "image/jpeg")},
    )
```

Use streaming for binary content so large files are not buffered in memory:

```python
with sdk.stream("getMediaContent", path={"media_id": media_id}) as response:
    with open("download.bin", "wb") as output:
        for chunk in response.iter_bytes():
            output.write(chunk)
```

`AsyncVediSMM.stream` is an async context manager and exposes `response.aiter_bytes()`.

## Errors

All SDK failures derive from `VediSMMError`:

- `ConfigurationError`: invalid local arguments or token provider failure.
- `TransportError`: network failure; `TimeoutError` is its timeout subtype.
- `RedirectError`: any HTTP redirect was rejected.
- `DecodeError`: malformed or oversized response.
- `ApiError`: Problem Details response, with `status`, `code`, `detail`, `errors`, `request_id`, and optional `retry_after`.
- `RateLimitError`: HTTP 429.
- `PreconditionFailedError`: HTTP 412.
- `JobFailedError`: terminal publication-job failure or cancellation.

Log `request_id` for support correlation. Do not log request bodies or credentials. The SDK removes provided tokens and secret-shaped nested fields from exceptions, but application logging still needs its own data policy.

## Webhooks

Verify the exact raw HTTP body before decoding JSON. Never reserialize the payload:

```python
from vedismm import verify_webhook_signature

valid = verify_webhook_signature(
    secret=webhook_secret,
    timestamp=request.headers["VediSMM-Timestamp"],
    signature=request.headers["VediSMM-Signature"],
    body=raw_request_body,
    event_id=request.headers["VediSMM-Event-Id"],
    replay_store=atomic_replay_store,
)
```

The store must implement atomic `claim(event_id) -> bool`: return `True` only for the first durable claim. The helper verifies `v1=<lowercase hex>` using HMAC-SHA256, constant-time comparison, and a 300-second timestamp tolerance by default. The asynchronous helper accepts an async store.

Only acknowledge a delivery with `2xx` after the event ID is durably stored. Delivery semantics are at least once.

## Advanced transport configuration

Constructor controls include `timeout`, `max_retries`, `retry_base_delay`, `max_response_bytes`, and `max_error_bytes`. Defaults are intentionally finite. Redirect following is always disabled and cannot be enabled through SDK configuration.

For tests, inject `httpx.MockTransport`. Do not send production-mutating smoke requests from automated package tests.


## Calendar readiness, CSV import, and publishing recovery

| Operation | SDK |
| --- | --- |
| Readiness | `sdk.calendar.get_calendar_readiness` |
| Preview import | `sdk.calendar.preview_calendar_import` |
| Commit import | `sdk.calendar.commit_calendar_import` |
| Recover copy | `sdk.jobs.recover_post_target` |

Fetch calendar readiness for the next seven days to see affected posts and the recommended reconnect action for each account. Look at the per-target status and recovery information when a post has multiple destinations. Successful and uncertain targets are excluded from the recovery workflow.

For CSV import, upload image files to private media first and supply a filename-to-media-ID map together with the CSV text. Inspect the preview rows and resolve blocking errors. To schedule the reviewed batch, submit the same input plus `preview_hash` and a fresh `Idempotency-Key`. A changed preview must be reviewed again. Save the key to replay the same submission after a network interruption.

Use the account connection workflow for authorized reconnection. Once repaired, submit the exact skipped `target_id` to the recovery operation. Include the optional post `version` to detect a stale selection. To recover at a later time, provide a future RFC 3339 `scheduled_at`. Check the returned publication job before treating delivery as complete. See the [REST documentation](https://vedismm.ru/docs/api).

## Share a VK community post to stories

Send `{"account_ids":[42],"content":"News","vk_story":true}` to `POST /posts/constraints` before creating a draft. Replace 42 with a connected VK community account ID. The same optional top-level boolean works for creating or updating a post and for plugin drafts. It defaults to false. On PATCH, omit it to preserve the choice or send false to clear it. Review `options.vk_story` on a post and `vk_story` in preflight before confirming.

After each successful community wall post, a separate story links to that post. It uses the first photo or MP4 attachment, or a text card if there is no media. This includes scheduled posts. Check the story separately if it fails. Do not republish the wall post. Personal pages and standalone stories are excluded.

Use `comments_disabled_for` with `["vk","ok"]` to close comments on selected networks. Omit the first comment there. For a VK carousel, `vk_photo_crops` takes one rectangle per selected photo, for example `[{"media_id":31,"x":0,"y":0,"width":10000,"height":8000}]`. Coordinates start at the top left, in ten-thousandths of each original dimension. Send [] on PATCH to reset either list.

[All 126 operations, parameters, permissions and responses](https://vedismm.ru/docs/api) include VK post analytics and mobile activity, comments, thread details and replies.

## VK community message button

Send `"vk_message_button": true` at the top level of a constraint check or draft request. Connect a community via VK ID, enable its messages and attach 1–10 photos without video. The button opens the chat of the publishing community. Check `options.vk_message_button` in the post response and `vk_message_button` at preflight. Omit the field on PATCH to keep the choice or send `false` to disable it. Obtain fresh approval after changes.

## Audience report

Use `get_analytics_audience_report` under analytics with `analytics:read`. Example request `GET /api/v1/analytics/audience-report?days=30&limit=20&page=1`. Optionally filter by `network` and `account_id`. Read today's UTC totals from `data.overview` and `groups`, latest account readings from `rows` and 7, 30 or 90 days of history including both boundaries from `series`. While `has_more` is true, increment `page` for more accounts. Never sum page summaries. `null` means unavailable. Changes over 1, 7 and 30 days compare objects measured on both dates.

Use `/analytics/audience-report` for integrations. The `/mobile/audience` endpoint requires a mobile app session.

<!-- vedismm:begin -->
## Read-only analytics for one VK community

Use an owner session with `create_personal_token`. Pass `vk_account_id` from `list_accounts` and only `analytics:read` in `scopes`. The token permits `getAnalyticsAudienceReport` and `listAnalyticsVkPosts` for that connection only. Omit `account_id` and `group_id`. Use a separate publishing token. [REST examples](https://vedismm.ru/docs/api#vk-analytics-token)

## Agency client sites

Ask the owner to enable ChatGPT and API under agency access. In the agency client list choose Site token. Use it as the server-side Bearer token for this site only. Isolate configuration per client. Check destinations and start with a draft. Reset stored destination, project and post IDs when switching clients. Stop queued retries after revocation and obtain a new token after renewed consent. Never send credentials to chat or browser code.

## Connecting VK and limiting access to one community

For `start_account_connection` use `accounts:write`, a new `Idempotency-Key` and `{"network":"vk","mode":"manual","credentials":{"access_token":"<community key>","community":"club123"}}`. VediSMM verifies ownership and wall permission. Omit `community` to infer the owner from the key. Use VK ID for video.

To restrict an integration, pass the VediSMM connection ID from `list_accounts` as `vk_account_id` in `create_personal_token`. With this token send `{"account_ids":[42],"content":"Draft"}` to `create_post_draft`. Replace 42 with your connection ID. For HTTP 403 `community_token_restricted`, check the destination and use only files uploaded with this token. [Verify without publishing](https://vedismm.ru/docs/api#vk-community-token)

All integrations in a workspace share 120 requests per minute and 3000 per hour. On HTTP 429, wait for `Retry-After`.

## Threads

When Threads is available, use OAuth. Read `token_expires_at` and `recommended_action` from `list_accounts`. For `reconnect`, ask the owner to sign in again. Check the job and the individual target for publication confirmation. A container ID alone cannot confirm success. If the outcome is unknown, check the profile before retrying.

## RSS and Atom

Use an owner token with `posts:read` to call `POST /api/v1/rss/preview`. Include the source ID and current version for edits. Show examples, mode, schedule and targets. After approval send the same settings and single-use `preview_token` within 15 minutes to `POST /api/v1/rss/sources` or `PUT /api/v1/rss/sources/{id}`. Existing entries are skipped. Writes require `posts:write`, `posts:publish` and a fresh Idempotency-Key per action. Reuse the key only to retry the same request after transport failure. To pause, send JSON containing `version` to `POST /api/v1/rss/sources/{id}/pause`. On conflict read the source again and confirm changes.
<!-- vedismm:end -->
