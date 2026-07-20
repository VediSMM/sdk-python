# Changelog

All notable changes to this project are documented here.

## 0.1.1 - 2026-07-20

- Send the same authenticated credential through `Authorization: Bearer` and the managed `X-API-Token` proxy fallback.
- Default to `Accept-Encoding: identity` to avoid malformed compression metadata observed on the production edge; callers may explicitly opt into another encoding.

## 0.1.0 - 2026-07-19

- Added typed synchronous and native asynchronous clients for all 83 VediSMM user API v1 operations.
- Added safe authentication, manual redirect rejection, bounded retries and response sizes, Problem Details errors, ETag and idempotency support.
- Added cursor pagination, publication-job waiters, media streaming, UUID v4 keys, and raw-body webhook verification with replay protection.
- Added English and Russian documentation, executable examples, package artifacts, and Python 3.9–3.13 CI.
