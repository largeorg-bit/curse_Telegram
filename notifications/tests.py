from datetime import time, timedelta
from unittest.mock import patch

import requests
from django.test import TestCase, override_settings
from django.utils import timezone

from habits.models import Habit, User

from .tasks import send_due


@override_settings(TELEGRAM_BOT_TOKEN="fake")
class TaskTests(TestCase):
    def setUp(self):
        user = User.objects.create(username="reader", telegram_chat_id=123)
        self.due = timezone.now() - timedelta(minutes=1)
        self.habit = Habit.objects.create(
            owner=user,
            time=time(10),
            next_due=self.due,
            period=3,
            action="read",
            place="home",
            duration=60,
            reward="tea",
        )

    @patch("notifications.tasks.requests.post")
    def test_delivery(self, post):
        post.return_value.json.return_value = {"ok": True}
        self.assertEqual(send_due.apply(throw=True).get(), 1)
        self.assertEqual(send_due(), 0)
        post.assert_called_once()
        data = post.call_args.kwargs["json"]
        self.assertEqual(data["chat_id"], 123)
        self.assertIn("tea", data["text"])
        self.habit.refresh_from_db()
        self.assertEqual(self.habit.next_due, self.due + timedelta(days=3))

    @patch("notifications.tasks.requests.post", side_effect=requests.Timeout)
    def test_retry(self, post):
        with self.assertLogs("notifications.tasks"):
            self.assertEqual(send_due(), 0)
        self.assertEqual(send_due(), 0)
        post.assert_called_once()
        self.habit.refresh_from_db()
        self.assertEqual(self.habit.next_due, self.due)
        Habit.objects.update(claimed_until=self.due)
        with self.assertLogs("notifications.tasks"):
            send_due()
        self.assertEqual(post.call_count, 2)
