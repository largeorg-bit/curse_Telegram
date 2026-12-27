import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Проверить токен или отправить тест в указанный личный чат"

    def add_arguments(self, parser):
        parser.add_argument("--chat-id", type=int)

    def handle(self, *args, **options):
        token = settings.TELEGRAM_BOT_TOKEN
        if not token:
            raise CommandError("Заполните TELEGRAM_BOT_TOKEN в .env")
        chat = options["chat_id"]
        if chat is not None and chat <= 0:
            raise CommandError("Укажите положительный ID личного чата.")
        method = "sendMessage" if chat else "getMe"
        data = (
            {"chat_id": chat, "text": "Трекер привычек: тест доставки ✅"}
            if chat
            else {}
        )
        try:
            response = requests.post(
                f"https://api.telegram.org/bot{token}/{method}", json=data, timeout=10
            )
            result = response.json()
        except (requests.RequestException, ValueError):
            raise CommandError(
                "Нет ответа от Telegram. Проверьте соединение."
            ) from None
        if not result.get("ok"):
            hint = {
                401: "Проверьте токен.",
                404: "Проверьте формат токена.",
                400: "Проверьте ID чата и отправьте /start боту.",
                403: "Разблокируйте бота и отправьте /start.",
            }.get(response.status_code, "Повторите запрос позже.")
            raise CommandError(f"Telegram HTTP {response.status_code}. {hint}")
        if chat:
            self.stdout.write("Telegram принял тестовое сообщение.")
        else:
            self.stdout.write("Бот @" + result["result"]["username"])
