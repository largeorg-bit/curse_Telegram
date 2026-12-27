import logging
from datetime import timedelta

import requests
from celery import shared_task
from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from habits.models import Habit

logger = logging.getLogger(__name__)


@shared_task
def send_due():
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        return 0
    now = timezone.now()
    due = Habit.objects.filter(
        next_due__lte=now, owner__telegram_chat_id__isnull=False
    ).filter(Q(claimed_until=None) | Q(claimed_until__lte=now))
    sent = 0
    for habit in due.select_related("owner", "related_habit"):
        lease = timezone.now() + timedelta(minutes=2)
        if not due.filter(pk=habit.pk, next_due=habit.next_due).update(
            claimed_until=lease
        ):
            continue
        text = f"{habit.time:%H:%M} — {habit.action}. Место — {habit.place}."
        reward = habit.related_habit.action if habit.related_habit else habit.reward
        if reward:
            text += f" Награда — {reward}."
        try:
            response = requests.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": habit.owner.telegram_chat_id, "text": text},
                timeout=10,
            )
            response.raise_for_status()
            if not response.json().get("ok"):
                raise ValueError
        except (requests.RequestException, ValueError):
            logger.warning("Не отправлено напоминание для привычки %s", habit.pk)
            continue
        start = timezone.localtime(habit.next_due)
        days = (timezone.localdate() - start.date()).days
        following = start + timedelta(days=days // habit.period * habit.period)
        if following <= timezone.localtime():
            following += timedelta(days=habit.period)
        Habit.objects.filter(pk=habit.pk, claimed_until=lease).update(
            next_due=following, claimed_until=None
        )
        sent += 1
    return sent
