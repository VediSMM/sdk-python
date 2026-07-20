# VediSMM SDK для Python

[English](README.md) · [Документация API](https://vedismm.ru/docs/api) · [Подробное руководство](docs/ru/guide.md)

Официальный типизированный Python SDK для всех 83 пользовательских операций VediSMM API v1. В комплекте синхронный и нативный асинхронный клиенты, предметные сервисы, cursor-пагинация, ожидание задач публикации, потоковая загрузка медиа, идемпотентность и безопасная проверка webhook-подписей.

- Python 3.9–3.13
- sync и native async на базе `httpx`
- административных методов нет
- версия пакета `0.1.1` (до 1.0)

## Установка

Первый релиз распространяется из неизменяемого GitHub-тега; публикация в реестр пакетов пока намеренно не выполняется:

```bash
python -m pip install "vedismm @ git+https://github.com/VediSMM/sdk-python.git@v0.1.1"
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

Доступны сервисы `system`, `auth`, `profile`, `sessions`, `audit`, `personal_tokens`, `preferences`, `networks`, `connections`, `accounts`, `groups`, `media`, `posts`, `jobs`, `calendar`, `analytics` и `webhooks`. Каждая операция API принадлежит ровно одному именованному snake_case-методу; CI проверяет точное покрытие 83/83.

Методы принимают нужные транспортные параметры: `path`, `query`, `json`, `content`, `files`, `headers`, `idempotency_key`, `if_match` и `timeout`. Для универсальных интеграций доступен низкоуровневый `call(operation_id, ...)`.

## Ошибки

Перехватывайте наиболее точный тип:

```python
from vedismm import ApiError, RateLimitError

try:
    sdk.posts.get_post(path={"post_id": post_id})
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
