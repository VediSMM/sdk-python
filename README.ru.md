# VediSMM SDK для Python

[English](README.md) · [Документация API](https://vedismm.ru/docs/api) · [Подробное руководство](docs/ru/guide.md)

Официальный типизированный Python SDK для всех 126 пользовательских операций VediSMM API v1. В комплекте синхронный и нативный асинхронный клиенты, неизменяемые трекинговые ссылки, аналитика кликов, cursor-пагинация, ожидание задач публикации, потоковая загрузка медиа, идемпотентность и безопасная проверка webhook-подписей.

- Python 3.9–3.13
- sync и native async на базе `httpx`
- административных методов нет
- версия пакета `0.11.0` (до 1.0)

## Установка

Первый релиз распространяется из неизменяемого GitHub-тега; публикация в реестр пакетов пока намеренно не выполняется:

```bash
python -m pip install "vedismm @ git+https://github.com/VediSMM/sdk-python.git@v0.11.0"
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

Доступны сервисы `system`, `auth`, `profile`, `sessions`, `audit`, `personal_tokens`, `preferences`, `networks`, `connections`, `accounts`, `groups`, `media`, `posts`, `jobs`, `calendar`, `projects`, `plugin_publications`, `analytics`, `tracking_links`, `tracking_analytics` и `webhooks`. Каждая операция API принадлежит ровно одному именованному snake_case-методу; CI проверяет точное покрытие 126/126.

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

## История к записи сообщества ВК

Перед созданием черновика передайте `{"account_ids":[42],"content":"Новости","vk_story":true}` в `POST /posts/constraints`. Замените 42 на ID подключения сообщества. Поле `vk_story` верхнего уровня также принимают создание и изменение записи и создание черновика плагина. По умолчанию оно выключено. В PATCH пропуск сохраняет выбор, false отключает историю. Проверьте `options.vk_story` в записи и `vk_story` при предварительной проверке публикации.

После успешной публикации на стене каждого сообщества, в том числе по расписанию, отдельно выходит история со ссылкой на запись. Она использует первое вложение (фото или MP4), без вложений — карточку с началом текста. При ошибке проверьте статус истории отдельно. Повторять публикацию на стене не нужно. Опция недоступна для личных страниц и самостоятельных историй.

Передайте `comments_disabled_for` со значением `["vk","ok"]`, чтобы закрыть комментарии в выбранных сетях. Не добавляйте туда первый комментарий. В карусели ВК задайте по одному кадру на выбранное фото в `vk_photo_crops`, например `[{"media_id":31,"x":0,"y":0,"width":10000,"height":8000}]`. Координаты отсчитываются от левого верхнего угла в десятитысячных долях ширины и высоты исходника. Для сброса любого из списков передайте [] в PATCH.

[Справочник всех 126 методов с параметрами, правами и ответами](https://vedismm.ru/docs/api) включает аналитику записей ВК, мобильную активность, список комментариев, просмотр ветки и ответ.

## Кнопка под фото ВКонтакте

Передайте `"vk_message_button": true` на верхнем уровне запроса проверки или создания черновика. Выберите сообщество с включёнными сообщениями, подключённое через VK ID, и приложите от 1 до 10 фото без видео. Кнопка «Написать сообществу» открывает чат с группой, в которой опубликован пост. В ответе проверьте `options.vk_message_button`, при проверке перед публикацией — `vk_message_button`. В PATCH пропуск поля сохраняет выбор, `false` отключает кнопку. После изменения подтвердите публикацию заново.

## Лимиты запросов

В заголовке `X-VediSMM-Client` передаётся метка `sdk-python`. API, MCP, SDK и плагины одного владельца используют общий лимит. При HTTP 429 дождитесь окончания паузы из `Retry-After` в секундах. Текущий расход виден в [кабинете](https://vedismm.ru/app/api).

## Аудитория

Метод `get_analytics_audience_report` в разделе аналитики вызывает `GET /api/v1/analytics/audience-report?days=30&limit=20&page=1` с правом `analytics:read`. Можно указать `network` и `account_id`. В `data.overview` и `groups` — итоги за сегодня по UTC, в `rows` — аккаунты и последние замеры, в `series` — история за 7, 30 или 90 дней с обеими границами. При `has_more=true` запросите следующую страницу аккаунтов. Не складывайте сводки страниц. `null` означает отсутствие замера. Изменения за 1, 7 и 30 дней учитывают только объекты с замерами на обе даты.

Для пользовательских интеграций выбирайте `/analytics/audience-report`. Маршрут `/mobile/audience` предназначен для сессии мобильного приложения.
