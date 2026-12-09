"""Offline mocked unit tests for Webex Teams HTTPS REST client."""

import unittest
from unittest.mock import MagicMock

from src.webex_client import WebexClient


class WebexClientTests(unittest.TestCase):
    def test_requires_token(self):
        with self.assertRaises(ValueError):
            WebexClient(token="")

    def test_get_me_uses_bearer_auth(self):
        mock_http = MagicMock()
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"id": "bot-123", "displayName": "Mae L1 Bot"}
        mock_http.get.return_value = mock_resp

        client = WebexClient(token="secret-token", http_client=mock_http)
        me = client.get_me()

        self.assertEqual(me["id"], "bot-123")
        args, kwargs = mock_http.get.call_args
        self.assertEqual(args[0], "https://webexapis.com/v1/people/me")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer secret-token")

    def test_send_markdown_posts_expected_payload(self):
        mock_http = MagicMock()
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"id": "msg-1"}
        mock_http.post.return_value = mock_resp

        client = WebexClient(token="secret-token", http_client=mock_http)
        res = client.send_markdown("room-abc", "**Provisioned!**")

        self.assertEqual(res["id"], "msg-1")
        args, kwargs = mock_http.post.call_args
        self.assertEqual(args[0], "https://webexapis.com/v1/messages")
        self.assertEqual(kwargs["json"], {"roomId": "room-abc", "markdown": "**Provisioned!**"})

    def test_list_messages_returns_items(self):
        mock_http = MagicMock()
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"items": [{"id": "m1", "text": "/status"}]}
        mock_http.get.return_value = mock_resp

        client = WebexClient(token="secret-token", http_client=mock_http)
        items = client.list_messages("room-abc", max_items=5)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["text"], "/status")
        _, kwargs = mock_http.get.call_args
        self.assertEqual(
            kwargs["params"],
            {"roomId": "room-abc", "max": 5, "mentionedPeople": "me"},
        )


if __name__ == "__main__":
    unittest.main()
