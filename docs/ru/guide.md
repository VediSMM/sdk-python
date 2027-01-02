# Руководство по VediSMM Python SDK

Руководство относится к официальному пакету `vedismm` версии `0.11.0` и пользовательскому API v1. Канонические схемы запросов и ответов опубликованы в [документации API](https://vedismm.ru/docs/api).

## Установка

Используйте Python 3.9–3.13 и неизменяемый тег:

```bash
python -m pip install "vedismm @ git+https://github.com/VediSMM/sdk-python.git@v0.11.0"
```

В приложениях фиксируйте тег, а не подвижную ветку.

## Аутентификация и жизненный цикл

Передайте токен или функцию без аргументов, возвращающую актуальный токен:

```python
import os

from vedismm import VediSMM

with VediSMM(access_token=lambda: os.environ["VEDISMM_TOKEN"]) as sdk:
    profile = sdk.profile.get_me().data["data"]
```

Для async используйте `async with AsyncVediSMM(...)`. Если вы передали собственный `httpx.Client` или `httpx.AsyncClient`, SDK его не закрывает. Публичные операции не вызывают provider токена.

Авторизованные запросы передают один credential через `Authorization: Bearer`
и управляемый SDK fallback `X-API-Token`; API отдаёт приоритет стандартному
заголовку. По умолчанию SDK задаёт `Accept-Encoding: identity`, обходя
некорректные compression metadata production edge. Другой encoding следует
включать явно только для проверенного intermediary.

Production base URL: `https://vedismm.ru/api/v1`. Пользовательский URL обязан использовать HTTPS; HTTP разрешён только для тестового localhost.

## Сервисы и аргументы вызова

В SDK 126 операций и 23 сервиса. Имена методов — стабильные snake_case-варианты operation ID:

```python
created = sdk.posts.create_post_draft(
    idempotency_key="draft-2026-07-19-0001",
    json={"content": "Привет", "account_ids": [42]},
)
post_id = created.data["data"]["id"]
post = sdk.posts.get_post(path={"id": post_id})
```

Keyword-only аргументы:

- `path` — значения path-параметров с корректным percent encoding;
- `query` — строки, числа, boolean, `None` и последовательности;
- `json`, `content`, `files` — взаимоисключающие формы тела;
- `headers` — дополнительные незарезервированные заголовки;
- `idempotency_key` — стабильный ключ мутации;
- `if_match` — актуальный сильный ETag;
- `timeout` — положительный таймаут вызова.

Низкоуровневый `sdk.call("getMe")` предназначен для универсальных инструментов. В прикладном коде предпочтительны именованные методы.

## Раскладка фотографий в сообществе ВКонтакте

Для обычной записи с 2–10 фотографиями без других медиа передайте `vk_photo_layout` на одном уровне с `media_ids`. Значение `"grid"` включает сетку, `"carousel"` — карусель по умолчанию. Если пропустить поле в PATCH, сохранится прежний выбор. Настройка не влияет на истории, личные страницы и другие соцсети.

Подставьте ID подключённого сообщества и двух загруженных фотографий. Пример проверяет ограничения и сохраняет черновик без публикации.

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

Чтобы вернуть карусель, вызовите `update_post_draft` с актуальным ETag и телом `{"vk_photo_layout": "carousel"}`. Для `create_plugin_publication_draft` добавьте в запрос `project_id`. В сохранённой записи раскладка доступна в `data.options.vk_photo_layout`. Перед подтверждением публикации проверьте поле `data.vk_photo_layout` в ответе `preflight_plugin_publication`.

## Трекинговые ссылки

`tracking_links` покрывает immutable lifecycle: `create`, `list`, `iterate`, `get`, `disable` и `archive`. Destination нельзя обновить; для другого адреса создайте новую ссылку.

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

`idempotency_key` у `create` и `if_match` у `disable`/`archive` — обязательные keyword-only аргументы. `headers` и `timeout` — необязательные call options. `list` и `iterate` используют существующий opaque cursor и не интерпретируют его содержимое.

## Трекинговая аналитика

У `tracking_analytics` шесть endpoint-ов: `summary`, `timeseries`, `links`, `posts`, `sources` и `geo`. Каждый вызов требует включительные UTC-даты `from_date`/`to_date`; API принимает диапазон не более 366 дней. Необязательные `link_id`, `post_id` и строгий `TrackingNetwork` задаются keyword-only. У list endpoint-ов дополнительно есть `cursor` и `limit`; `iter_links`, `iter_posts` и `iter_sources` сохраняют фильтры и следуют только `meta.next_cursor`.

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

Сеть запроса ограничена закрытым canonical literal-набором. Поля `network` в ответах остаются обычными строками, поэтому новая включённая на сервере сеть продолжит декодироваться. Nullable поля link/post/target/title и timestamps точно повторяют контракт.

Страна появляется с первого human click. Города показываются только после server privacy threshold и представлены локальной GeoJSON `FeatureCollection` из `Point` в порядке `[longitude, latitude]`, округлённых API до 0,1°. SDK не обращается к внешнему геосервису и не раскрывает IP, User-Agent, visitor fingerprint или tile URL.

Трекинг публикации opt-in. Типизированная опция имеет вложенную форму ниже; если `options` не отправлены, API возвращает канонические defaults `false`/`false`, не меняя сохранённый авторский контент:

```python
tracking_options: PostTrackingRequestOptions = {
    "tracking": {"shorten_links": False, "add_source": False}
}
```

SDK отправляет mapping как есть и не добавляет defaults в request body.

## Идемпотентность и retry

Если предметного ключа нет, создайте UUID v4:

```python
from vedismm import new_idempotency_key

result = sdk.jobs.publish_post(
    path={"id": post_id},
    idempotency_key=new_idempotency_key(),
    json={},
)
```

Один ключ можно повторять только для полностью того же запроса. SDK автоматически повторяет `GET`, `PUT`, `DELETE` либо запрос со стабильным idempotency key. Multipart не повторяется: поток файла может быть неперематываемым. Число попыток и задержки ограничены; `Retry-After` учитывается максимум до 30 секунд.

## ETag

Сохраните `result.etag` и передайте его в изменяющую операцию:

```python
current = sdk.groups.get_group(path={"group_id": group_id})
updated = sdk.groups.update_group(
    path={"group_id": group_id},
    if_match=current.etag,
    json={"name": "Редакция"},
)
```

При устаревшем ETag возникает `PreconditionFailedError`. Перечитайте ресурс и заново примените намерение пользователя.

## Cursor-пагинация

Helper следует по `meta.next_cursor`, проверяет формат страницы и обнаруживает cursor loop:

```python
from vedismm import paginate

for account in paginate(sdk, "listAccounts", query={"limit": 50}):
    print(account["id"])
```

Для async есть `paginate_async`. После остановки итерации фоновых запросов не остаётся.

## Задачи публикации

Публикация возвращает durable job. Ожидание всегда задавайте с конечным таймаутом:

```python
from vedismm import wait_for_job

accepted = sdk.jobs.publish_post(
    path={"id": post_id},
    idempotency_key=new_idempotency_key(),
    json={},
)
job = wait_for_job(sdk, accepted.data["data"]["id"], timeout=120, interval=1)
```

Ошибка или отмена job вызывает `JobFailedError`, истечение срока — SDK `TimeoutError`. Async-вариант: `wait_for_job_async`.

## Загрузка и скачивание медиа

`files` использует multipart-формат `httpx`:

```python
with open("image.jpg", "rb") as image:
    uploaded = sdk.media.upload_media(
        files={"file": ("image.jpg", image, "image/jpeg")},
    )
```

Большие бинарные ответы скачивайте потоком:

```python
with sdk.stream("getMediaContent", path={"media_id": media_id}) as response:
    with open("download.bin", "wb") as output:
        for chunk in response.iter_bytes():
            output.write(chunk)
```

У `AsyncVediSMM.stream` используется async context manager и `response.aiter_bytes()`.

## Ошибки

Все ошибки наследуют `VediSMMError`:

- `ConfigurationError` — неверная локальная конфигурация;
- `TransportError` и его подтип `TimeoutError` — сеть и таймаут;
- `RedirectError` — отклонённый HTTP redirect;
- `DecodeError` — повреждённый или слишком большой ответ;
- `ApiError` — Problem Details с `status`, `code`, `detail`, `errors`, `request_id`, `retry_after`;
- `RateLimitError` — HTTP 429;
- `PreconditionFailedError` — HTTP 412;
- `JobFailedError` — терминальная ошибка или отмена job.

Для поддержки логируйте `request_id`, но не тело запроса и не credential. SDK очищает переданный токен и секретные поля из исключений; политика логирования приложения всё равно обязательна.

## Webhook

Проверяйте исходные байты HTTP body до JSON parsing и никогда не подписывайте повторно сериализованный объект:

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

Хранилище реализует атомарный `claim(event_id) -> bool` и возвращает `True` только при первом durable claim. Helper проверяет `v1=<lowercase hex>` через HMAC-SHA256, constant-time comparison и по умолчанию допускает timestamp в пределах 300 секунд. Для async предусмотрен отдельный helper и async store.

Отвечайте `2xx` только после устойчивого сохранения event ID. Доставка имеет семантику at least once.

## Настройки транспорта

Конструктор принимает `timeout`, `max_retries`, `retry_base_delay`, `max_response_bytes`, `max_error_bytes`. Все значения по умолчанию конечны. Следование redirect намеренно невозможно включить.

В тестах передавайте `httpx.MockTransport`. Автотесты SDK не должны выполнять изменяющие production-запросы.


## Проверка расписания, импорт CSV и восстановление публикаций

| Операция | SDK |
| --- | --- |
| Проверка расписания | `sdk.calendar.get_calendar_readiness` |
| Предпросмотр импорта | `sdk.calendar.preview_calendar_import` |
| Запись импорта | `sdk.calendar.commit_calendar_import` |
| Восстановление копии | `sdk.jobs.recover_post_target` |

Проверка календаря за ближайшие семь дней показывает конкретные публикации под риском и действие по каждому подключению. Проверяйте состояние и данные восстановления каждой копии в постах с несколькими целями. Успешные и неопределённые отправки исключаются из восстановления.

Для импорта CSV сначала загрузите изображения в медиатеку. Передайте текст CSV и соответствие имён файлов ID загруженных изображений. Проверьте строки предпросмотра и исправьте блокирующие ошибки. Для записи в расписание передайте те же входные данные, `preview_hash` и новый `Idempotency-Key`. Изменившийся предпросмотр требует повторной проверки. Сохраняйте ключ для точного повтора запроса после обрыва связи.

Переподключение выполняется через штатный сценарий авторизации. После восстановления передайте точный `target_id` пропущенной копии. Необязательная версия поста `version` защищает от устаревшего выбора. Для отправки позже укажите будущее `scheduled_at` в формате RFC 3339. Проверяйте статус задания перед тем, как считать копию опубликованной. [Документация REST API](https://vedismm.ru/docs/api).

## История к записи сообщества ВК

Перед созданием черновика передайте `{"account_ids":[42],"content":"Новости","vk_story":true}` в `POST /posts/constraints`. Замените 42 на ID подключения сообщества. Поле `vk_story` верхнего уровня также принимают создание и изменение записи и создание черновика плагина. По умолчанию оно выключено. В PATCH пропуск сохраняет выбор, false отключает историю. Проверьте `options.vk_story` в записи и `vk_story` при предварительной проверке публикации.

После успешной публикации на стене каждого сообщества, в том числе по расписанию, отдельно выходит история со ссылкой на запись. Она использует первое вложение (фото или MP4), без вложений — карточку с началом текста. При ошибке проверьте статус истории отдельно. Повторять публикацию на стене не нужно. Опция недоступна для личных страниц и самостоятельных историй.

Передайте `comments_disabled_for` со значением `["vk","ok"]`, чтобы закрыть комментарии в выбранных сетях. Не добавляйте туда первый комментарий. В карусели ВК задайте по одному кадру на выбранное фото в `vk_photo_crops`, например `[{"media_id":31,"x":0,"y":0,"width":10000,"height":8000}]`. Координаты отсчитываются от левого верхнего угла в десятитысячных долях ширины и высоты исходника. Для сброса любого из списков передайте [] в PATCH.

[Справочник всех 126 методов с параметрами, правами и ответами](https://vedismm.ru/docs/api) включает аналитику записей ВК, мобильную активность, список комментариев, просмотр ветки и ответ.

## Кнопка под фото ВКонтакте

Передайте `"vk_message_button": true` на верхнем уровне запроса проверки или создания черновика. Выберите сообщество с включёнными сообщениями, подключённое через VK ID, и приложите от 1 до 10 фото без видео. Кнопка «Написать сообществу» открывает чат с группой, в которой опубликован пост. В ответе проверьте `options.vk_message_button`, при проверке перед публикацией — `vk_message_button`. В PATCH пропуск поля сохраняет выбор, `false` отключает кнопку. После изменения подтвердите публикацию заново.

## Аудитория

Метод `get_analytics_audience_report` в разделе аналитики вызывает `GET /api/v1/analytics/audience-report?days=30&limit=20&page=1` с правом `analytics:read`. Можно указать `network` и `account_id`. В `data.overview` и `groups` — итоги за сегодня по UTC, в `rows` — аккаунты и последние замеры, в `series` — история за 7, 30 или 90 дней с обеими границами. При `has_more=true` запросите следующую страницу аккаунтов. Не складывайте сводки страниц. `null` означает отсутствие замера. Изменения за 1, 7 и 30 дней учитывают только объекты с замерами на обе даты.

Для пользовательских интеграций выбирайте `/analytics/audience-report`. Маршрут `/mobile/audience` предназначен для сессии мобильного приложения.

<!-- vedismm:begin -->
## Только аналитика одного сообщества ВК

В сессии владельца вызовите `create_personal_token`. Передайте `vk_account_id` из `list_accounts` и единственное право `analytics:read` в `scopes`. Доступны `getAnalyticsAudienceReport` и `listAnalyticsVkPosts` только для этого подключения. Пропустите `account_id` и `group_id`. Для автопостинга создайте отдельный токен. [Примеры REST](https://vedismm.ru/docs/api#vk-analytics-token)

## Сайт клиента агентства

Попросите владельца включить «Разрешить ChatGPT и API» в разделе «Доступ агентств». В списке клиентов выберите «Токен для сайта». Укажите его как Bearer-токен только на сервере этого сайта. Для каждого клиента используйте отдельную конфигурацию. Проверьте список площадок и начните с черновика. При смене клиента сбросьте сохранённые ID площадок, проектов и постов. После отзыва разрешения остановите очередь и запросите новый токен. Не передавайте ключ в чат или браузер.

## Подключение ВК и доступ к одному сообществу

Для ручного подключения через `start_account_connection` используйте право `accounts:write`, новый `Idempotency-Key` и тело `{"network":"vk","mode":"manual","credentials":{"access_token":"<ключ сообщества>","community":"club123"}}`. Сервер проверяет владельца ключа и доступ к стене. Без поля `community` сервер определяет адресата по ключу. Для видео используйте VK ID.

Для приложения, которому нужно одно сообщество, создайте отдельный токен ВедиSMM. В `create_personal_token` передайте `vk_account_id` из `list_accounts`. Это ID подключения ВедиSMM. Пример тела запроса для `create_post_draft` с таким токеном — `{"account_ids":[42],"content":"Черновик"}`. Замените 42 на свой ID. При 403 `community_token_restricted` проверьте адресата и принадлежность файлов этому токену. [Проверка без публикации](https://vedismm.ru/docs/api#vk-community-token)

Лимит кабинета для всех интеграций составляет 120 запросов в минуту и 3000 в час. При HTTP 429 дождитесь срока из `Retry-After`.

## Threads

Если доступно подключение Threads, используйте OAuth. Через `list_accounts` проверьте `token_expires_at` и `recommended_action`. При `reconnect` попросите владельца войти заново. Проверьте результат задания и конкретного адресата. ID контейнера ещё не подтверждает публикацию. Если результат неизвестен, сверьте профиль перед повтором.

## RSS и Atom

Используйте токен владельца. С правом `posts:read` вызовите `POST /api/v1/rss/preview` и покажите примеры, режим, расписание и площадки владельцу. Для изменения передайте ID источника и текущую версию. После подтверждения отправьте те же настройки с одноразовым `preview_token` в течение 15 минут через `POST /api/v1/rss/sources` или `PUT /api/v1/rss/sources/{id}`. Существующие записи пропускаются. Для записи нужны `posts:write`, `posts:publish` и новый Idempotency-Key на каждое действие. Повторяйте тот же запрос с тем же ключом только при сбое связи. Для паузы отправьте JSON с полем `version` в `POST /api/v1/rss/sources/{id}/pause`. При конфликте заново прочитайте настройки и согласуйте изменения.
<!-- vedismm:end -->
