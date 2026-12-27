import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from notifications.tasks import send_due


class Command(BaseCommand):
    help = "Локальный запуск напоминаний без Redis и Celery Beat"

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **options):
        try:
            while True:
                close_old_connections()
                count = send_due()
                self.stdout.write(f"Отправлено напоминаний: {count}", ending="\n")
                self.stdout.flush()
                if options["once"]:
                    return
                time.sleep(30)
        except KeyboardInterrupt:
            return
