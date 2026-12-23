# Changelog

## [0.9.1] - 2026-12-23

- Sync OpenAPI 1.17.1 and document VK community key verification, scoped drafts and workspace rate limits.

## [0.9.0] - 2026-12-20

- Add get_analytics_audience_report for per-network and per-account audience totals, changes and history (analytics:read, OpenAPI 1.17.0).

## [0.8.1] - 2026-12-19

- The SDK identifies itself in authenticated requests. The operations manifest now matches OpenAPI 1.15.0.

## [0.8.0] - 2026-12-17

- Support the opt-in VK community message button via `vk_message_button` in OpenAPI 1.13.0.

## [0.7.0] - 2026-12-16

- Support optional linked VK community stories, comment controls and carousel photo crops.
- Sync all 117 OpenAPI 1.12.0 operations including VK analytics and four mobile endpoints.

## [0.6.0] - 2026-12-15

- Added optional `vk_photo_layout` for VK community posts in drafts, updates, constraint checks and plugin drafts. Omitting it on PATCH preserves the saved layout.
- The public `VkPhotoLayout` literal and request models work with both synchronous and asynchronous clients.
- Synchronized all 112 operations with OpenAPI 1.9.0.

## [0.5.0] - 2026-12-07

- Added agency client listing, invitation delivery and revocation.
- Adopted the canonical OpenAPI 1.8.0 contract with 112 operations.

All notable changes to this project are documented here.

## [0.4.0] - 2026-12-06

- Sync the SDK operation catalog with VediSMM API contract 1.6.0.
- Document posting JPEG and PNG photo attachments to the first comment on a VK wall post.

## 0.3.0 — 2026-12-03

- Synchronized the public API operation catalog, including projects and agent publication operations.
- Added calendar readiness, CSV validation and commit, and recovery of individual skipped publication targets.

## 0.2.0 - 2026-08-15

- Added typed synchronous and asynchronous Tracking links lifecycle services for create, list, get, disable, and archive; destinations remain immutable and no update method is exposed.
- Added six typed Tracking analytics endpoints with cursor iterators, strict request networks, open response network values, explicit nullability, and coarse GeoJSON city models.
- Synchronized all 94 operations and generic protocol capability metadata with canonical API contract 1.1.0 (`08e7b140…e40f8a`).
- Added nested post `TrackingSettings`; omitted post options keep the server's canonical `shorten_links: false` and `add_source: false` defaults without SDK-side request mutation.
- Pinned Hatchling below 1.28 so supported Twine 6 tooling receives compatible Core Metadata 2.4 artifacts rather than Metadata 2.5.

## 0.1.1 - 2026-07-20

- Send the same authenticated credential through `Authorization: Bearer` and the managed `X-API-Token` proxy fallback.
- Default to `Accept-Encoding: identity` to avoid malformed compression metadata observed on the production edge; callers may explicitly opt into another encoding.

## 0.1.0 - 2026-07-19

- Added typed synchronous and native asynchronous clients for all 83 VediSMM user API v1 operations.
- Added safe authentication, manual redirect rejection, bounded retries and response sizes, Problem Details errors, ETag and idempotency support.
- Added cursor pagination, publication-job waiters, media streaming, UUID v4 keys, and raw-body webhook verification with replay protection.
- Added English and Russian documentation, executable examples, package artifacts, and Python 3.9–3.13 CI.
