from unittest.mock import patch

from django.test import TestCase


class HealthCheckTests(TestCase):
    def test_healthz_returns_200_when_database_is_available(self):
        response = self.client.get("/healthz/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    @patch(
        "clinic.views.connection.cursor",
        side_effect=Exception("secret database failure details"),
    )
    def test_healthz_returns_503_when_database_fails(self, mock_cursor):
        response = self.client.get("/healthz/")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "error"})

    @patch(
        "clinic.views.connection.cursor",
        side_effect=Exception("secret database failure details"),
    )
    def test_healthz_does_not_expose_database_exception(self, mock_cursor):
        response = self.client.get("/healthz/")

        self.assertNotIn(
            b"secret database failure details",
            response.content,
        )

    def test_healthz_response_disables_caching(self):
        response = self.client.get("/healthz/")

        self.assertIn("no-store", response["Cache-Control"])
