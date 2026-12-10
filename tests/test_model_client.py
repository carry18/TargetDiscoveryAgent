import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from target_agent.model_client import ModelClient


class ModelClientTests(unittest.TestCase):
    def test_normalizes_pasted_configuration(self):
        client = ModelClient(" https://example.com/v1/chat/completions/ ", " Bearer test-key ", " model ")
        self.assertEqual(client.base_url, "https://example.com/v1")
        self.assertEqual(client.api_key, "test-key")
        self.assertEqual(client.model, "model")

    def test_auth_error_does_not_expose_credentials(self):
        client = ModelClient("https://example.com", "secret-test-key", "model")
        with patch("urllib.request.urlopen", side_effect=HTTPError("https://example.com", 401, "secret-test-key", {}, None)):
            with self.assertRaises(ValueError) as caught:
                client.test_connection()
        self.assertIn("401", str(caught.exception))
        self.assertNotIn("secret-test-key", str(caught.exception))

    def test_rejects_invalid_configuration(self):
        for url, key in [("https://example.com?key=secret", "key"), ("https://example.com", "bad key")]:
            with self.assertRaises(ValueError):
                ModelClient(url, key, "model")
