from datetime import datetime, timedelta

from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    telegram_chat_id = models.PositiveBigIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1)]
    )


class Habit(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    place = models.CharField(max_length=200)
    time = models.TimeField()
    action = models.CharField(max_length=250)
    is_pleasant = models.BooleanField(default=False)
    related_habit = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="used_by"
    )
    period = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(7)],
        help_text="Интервал в днях",
    )
    reward = models.CharField(max_length=250, blank=True)
    duration = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(120)], help_text="Секунды"
    )
    is_public = models.BooleanField(default=False)
    next_due = models.DateTimeField(editable=False, db_index=True)
    claimed_until = models.DateTimeField(null=True, editable=False)

    class Meta:
        ordering = ["id"]  # noqa: RUF012

    def save(self, *args, **kwargs):
        if not self.next_due:
            self.time = self._meta.get_field("time").to_python(self.time)
            now = timezone.localtime()
            due = timezone.make_aware(datetime.combine(now.date(), self.time))
            if due < now.replace(second=0, microsecond=0):
                due += timedelta(days=1)
            self.next_due = due
            self.claimed_until = None
        super().save(*args, **kwargs)
