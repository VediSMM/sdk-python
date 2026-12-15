# VediSMM SDK для Python

[English](README.md) · [Документация API](https://vedismm.ru/docs/api) · [Подробное руководство](docs/ru/guide.md)

Официальный типизированный Python SDK для всех 112 пользовательских операций VediSMM API v1. В комплекте синхронный и нативный асинхронный клиенты, неизменяемые трекинговые ссылки, аналитика кликов, cursor-пагинация, ожидание задач публикации, потоковая загрузка медиа, идемпотентность и безопасная проверка webhook-подписей.

- Python 3.9–3.13
- sync и native async на базе `httpx`
- административных методов нет
- версия пакета `0.6.0` (до 1.0)

## Установка

Первый релиз распространяется из неизменяемого GitHub-тега; публикация в реестр пакетов пока намеренно не выполняется:

```bash
python -m pip install "vedismm @ git+https://github.com/VediSMM/sdk-python.git@v0.6.0"
```

## Быстрый старт

Не храните токен в исходном коде:

```python
import os

from vedismm import VediSMM

with VediSMM(access_token=os.environ["VEDISMM_TOKEN"]) as sdk:
    result = sdk.profile.get_me()
    print(result.data["data"]["id"], result.request_id)
```

Асинхронный интерфейс повторяет синхронный:

```python
import os

from vedismm import AsyncVediSMM

async with AsyncVediSMM(access_token=os.environ["VEDISMM_TOKEN"]) as sdk:
    result = await sdk.accounts.list_accounts(query={"limit": 50})
```

Публичные операции, например `sdk.system.ping()`, работают без токена. SDK получает и отправляет токен только для методов с обязательной аутентификацией.

## Полный интерфейс API

Доступны сервисы `system`, `auth`, `profile`, `sessions`, `audit`, `personal_tokens`, `preferences`, `networks`, `connections`, `accounts`, `groups`, `media`, `posts`, `jobs`, `calendar`, `projects`, `plugin_publications`, `analytics`, `tracking_links`, `tracking_analytics` и `webhooks`. Каждая операция API принадлежит ровно одному именованному snake_case-методу; CI проверяет точное покрытие 112/112.

Методы принимают нужные транспортные параметры: `path`, `query`, `json`, `content`, `files`, `headers`, `idempotency_key`, `if_match` и `timeout`. Для универсальных интеграций доступен низкоуровневый `call(operation_id, ...)`.

## Трекинговые ссылки и аналитика

Создание неизменяемого destination требует стабильного ключа идемпотентности. Для lifecycle-мутаций нужен актуальный сильный ETag; метода update намеренно нет:

```python
created = sdk.tracking_links.create(
    {"destination_url": "https://example.com/article"},
    idempotency_key="campaign-2026-08-13",
)
if created.etag is None:
    raise RuntimeError("tracking response is missing ETag")
sdk.tracking_links.disable(created.data["data"]["id"], if_match=created.etag)
```

`tracking_analytics` предоставляет `summary`, `timeseries`, `links`, `posts`, `sources` и `geo`. Для cursor-обхода есть `iter_links`, `iter_posts` и `iter_sources`. В запросах сеть ограничена каноническим `TrackingNetwork`, а строка сети в ответе остаётся открытой для будущих платформ. Geo-ответ содержит totals по странам и coarse GeoJSON-точки городов; nullable поля link/post/target/title/timestamp сохраняются как `None`. Поле timeseries `date` всегда присутствует.

Трекинг публикации opt-in. `PostTrackingRequestOptions` содержит `TrackingSettings` с обязательными `shorten_links` и `add_source`; при отсутствии post options API нормализует оба значения в `false`. SDK не изменяет отправленное тело публикации.

## Ошибки

Перехватывайте наиболее точный тип:

```python
from vedismm import ApiError, RateLimitError

try:
    sdk.posts.get_post(path={"id": post_id})
except RateLimitError as error:
    print(error.retry_after, error.request_id)
except ApiError as error:
    print(error.status, error.code, error.detail, error.request_id)
```

Иерархия различает ошибки конфигурации, транспорта, таймаута, redirect, декодирования, rate limit, устаревшего ETag и общие API-ошибки. Токены и секретные поля ответа очищаются из сообщений об ошибках.

## Безопасность по умолчанию

- HTTPS обязателен, кроме явно заданного localhost для тестов.
- Redirect отклоняется, поэтому credential не уходит на другой origin.
- Retry ограничен и выполняется только для безопасных методов либо при стабильном ключе идемпотентности.
- Размер успешных ответов и ошибок ограничен.
- Переданный пользователем `httpx`-клиент остаётся его собственностью; созданный SDK клиент закрывается SDK.
- Webhook проверяется по исходным байтам тела constant-time сравнением, с допуском timestamp и атомарной защитой от replay.

Подробности про пагинацию, ETag, медиа, задачи публикации и webhook находятся в [русском руководстве](docs/ru/guide.md). Уязвимости отправляйте по правилам [SECURITY.md](SECURITY.md), а не в публичные issues.

## Лицензия

MIT. См. [LICENSE](LICENSE).

## Раскладка фотографий в сообществе ВКонтакте

Для обычной записи с 2–10 фотографиями без других медиа передайте `vk_photo_layout` на одном уровне с `media_ids`. Значение `"grid"` включает сетку, `"carousel"` — карусель по умолчанию. Если пропустить поле в PATCH, сохранится прежний выбор. Настройка не влияет на истории, личные страницы и другие соцсети.

## Фото в первом комментарии ВКонтакте

Загрузите JPEG или PNG методом загрузки медиа. При создании или редактировании черновика передайте до десяти ID через `first_comment_media_ids` в теле JSON. Поле `media_ids` относится к самой записи. Выберите хотя бы одну цель ВКонтакте с доступом к загрузке фото и при необходимости добавьте текст в `first_comment`. ВКонтакте может обработать фото при загрузке. Другие цели получают текст комментария, если поддерживают его. При редактировании пустой массив удаляет фото комментария, отсутствие поля сохраняет их.

Чтобы сохранить исходные байты и метаданные в медиатеке ВедиSMM, укажите текстовое поле `preserve_original=true` в multipart-запросе.

В параметре `files` добавьте `"preserve_original": (None, "true")` рядом с файлом, чтобы HTTPX передал текстовую часть.

## Агентские клиенты

Операции `listAgencyClients`, `inviteAgencyClient` и `revokeAgencyClient` входят в сервис агентства и работают с `agency:read` / `agency:write`. Клиент подтверждает приглашение в веб-кабинете.
