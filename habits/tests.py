from rest_framework.test import APITestCase

from .models import Habit, User


class ApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("test")
        self.other = User.objects.create_user("other")
        self.client.force_authenticate(self.user)
        self.url = "/api/habits/"
        self.data = {
            "action": "Читать",
            "time": "12:30",
            "place": "Дом",
            "duration": 120,
        }

    def test_auth(self):
        self.client = self.client_class()
        self.assertEqual(self.client.get(self.url).status_code, 401)
        data = {
            "username": "reader",
            "password": "abc-99Qj7zz!",
            "telegram_chat_id": 123,
        }
        response = self.client.post("/api/register/", data)
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        tokens = self.client.post("/api/token/", data).data
        access = self.client.post(
            "/api/token/refresh/", {"refresh": tokens["refresh"]}
        ).data["access"]
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + access)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_access(self):
        foreign = Habit.objects.create(
            owner=self.other, is_public=True, is_pleasant=True, **self.data
        )
        Habit.objects.create(owner=self.other, **self.data)
        for method in ("get", "put", "patch", "delete"):
            self.assertEqual(
                getattr(self.client, method)(f"{self.url}{foreign.pk}/").status_code,
                404,
            )
        public = self.client.get(self.url + "public/").data
        self.assertEqual(public["count"], 1)
        self.assertNotIn("owner", public["results"][0])
        self.assertEqual(self.client.get(self.url).data["count"], 0)
        self.assertEqual(
            self.client.post(
                self.url, dict(self.data, related_habit=foreign.pk)
            ).status_code,
            400,
        )

    def test_pages(self):
        for i in range(7):
            self.assertEqual(self.client.post(self.url, self.data).status_code, 201)
        page = self.client.get(self.url + "?limit=20&offset=1").data
        self.assertEqual(
            (page["count"], page["offset"], page["limit"], len(page["results"])),
            (7, 1, 5, 5),
        )
        self.assertEqual(
            len(self.client.get(self.url + "?offset=5").data["results"]), 2
        )

    def test_rules(self):
        for fields in [
            {"period": 0},
            {"period": 8},
            {"duration": 121},
            {"duration": 0},
            {"is_pleasant": True, "reward": "чай"},
        ]:
            self.assertEqual(
                self.client.post(self.url, self.data | fields).status_code, 400
            )
        pleasant = self.client.post(self.url, dict(self.data, is_pleasant=True)).data[
            "id"
        ]
        payload = dict(self.data, period=7, related_habit=pleasant)
        pk = self.client.post(self.url, payload).data["id"]
        url = f"{self.url}{pk}/"
        for fields in [
            {"reward": "чай"},
            {"is_pleasant": True},
            {"related_habit": pk},
        ]:
            self.assertEqual(self.client.patch(url, fields).status_code, 400)
        self.assertEqual(
            self.client.patch(
                f"{self.url}{pleasant}/", {"is_pleasant": False}
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.patch(
                url,
                {"time": "15:00", "related_habit": None, "reward": "чай"},
                format="json",
            ).status_code,
            200,
        )
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_docs(self):
        for path in ("docs", "schema"):
            self.assertEqual(self.client.get(f"/api/{path}/").status_code, 200)

    def test_cors(self):
        with self.settings(CORS_ALLOWED_ORIGINS=["https://spa.example"]):
            for origin in ("https://spa.example", "https://foreign.example"):
                response = self.client.options(
                    self.url,
                    HTTP_ORIGIN=origin,
                    HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
                    HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization,content-type",
                )
                expected = origin if origin == "https://spa.example" else None
                self.assertEqual(response.get("Access-Control-Allow-Origin"), expected)
