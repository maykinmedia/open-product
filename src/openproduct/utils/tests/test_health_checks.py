from django.test import TestCase


class HealthCheckTests(TestCase):
    def test_livez(self):
        response = self.client.get("/_healthz/livez/")
        self.assertEqual(response.status_code, 200)

    def test_readyz(self):
        response = self.client.get("/_healthz/readyz/")
        self.assertEqual(response.status_code, 200)
