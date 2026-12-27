# Трекер привычек

Django REST Framework, SQLite, JWT, Celery и Redis. Проверено на Python 3.12 в Windows.

## Запуск в PowerShell

После клонирования репозитория выполните один раз

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.lock
Copy-Item .env.template .env
.\.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Запишите полученный ключ в SECRET_KEY в .env. Не публикуйте .env. В ALLOWED_HOSTS укажите имена серверов через запятую, в CORS_ALLOWED_ORIGINS — адреса фронтенда со схемой и портом без завершающего слеша.

```powershell
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py runserver
```

Откройте [Swagger UI](http://127.0.0.1:8000/api/docs/) или [OpenAPI](http://127.0.0.1:8000/api/schema/). Статическая копия схемы находится в schema.yml.

## API

1. POST /api/register/ принимает username, password и необязательный telegram_chat_id.
2. POST /api/token/ принимает username и password, возвращает access и refresh. Передавайте заголовок Authorization со значением `Bearer <access>`. POST /api/token/refresh/ принимает refresh.
3. GET /api/habits/ и GET /api/habits/public/ возвращают личные привычки и публичные примеры соответственно. Оба требуют JWT. Параметры limit (по умолчанию и максимум 5) и offset (с 0). Ответ содержит count, limit, offset, next, previous и results.
4. POST /api/habits/ создаёт привычку. Пример тела запроса

```json
{"action":"Прочитать страницу","place":"Дома","time":"19:30","duration":90,"period":2,"reward":"Чашка чая","is_public":true}
```

5. GET, PUT, PATCH и DELETE /api/habits/{id}/ работают только для владельца. Для смены текстовой награды на свою приятную привычку отправьте PATCH с `{"reward":"","related_habit":3}`, заменив 3 на её ID. Приятную привычку создайте с is_pleasant=true без награды. Удаление связанной привычки очищает ссылку.

## Напоминания

Создайте бота командой /newbot в [BotFather](https://t.me/BotFather), сохраните токен в TELEGRAM_BOT_TOKEN и отправьте /start своему боту. ID личного чата можно найти в message.chat.id ответа метода getUpdates вашего бота. Передайте этот положительный номер при регистрации. В учебной версии владение чатом не проверяется. Перед публичным запуском добавьте подтверждение привязки через бота.

Для локальной проверки без Redis запустите в отдельном терминале

```powershell
.\.venv\Scripts\python manage.py run_reminders
```

Команда сразу проверяет все наступившие сроки и повторяет проверку каждые 30 секунд до Ctrl+C. Для одной проверки добавьте `--once`. Перед запуском Celery остановите локальную команду.

Для штатного запуска с Celery запустите Redis по адресу CELERY_BROKER_URL. Если установлен Docker, для стандартного адреса подойдёт команда

```powershell
docker run --rm -p 127.0.0.1:6379:6379 redis:7-alpine
```

В двух отдельных терминалах из каталога проекта запустите worker и один экземпляр beat

```powershell
.\.venv\Scripts\celery -A config worker -l info --pool=solo
.\.venv\Scripts\celery -A config beat -l info
```

Раз в минуту задача проверяет наступившие сроки. Первое напоминание запланировано на ближайшую указанную минуту в TIME_ZONE (по умолчанию Москва), затем каждые 1–7 дней. Изменение времени или периода пересчитывает старт. После простоя приходит одно напоминание за пропущенные сроки. После ошибки отправка повторяется при следующей проверке по истечении двух минут. Без токена или chat ID отправка пропускается.

## Проверки

```powershell
.\.venv\Scripts\coverage run manage.py test
.\.venv\Scripts\coverage report -m
.\.venv\Scripts\ruff check .
.\.venv\Scripts\python manage.py spectacular --validate --fail-on-warn --file schema.yml
```

Порог покрытия 80%. Тесты подменяют запросы к Telegram и выполняют задачу локально без брокера.
