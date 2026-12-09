"""Webex Teams REST API (HTTPS) client for Mae Team L1 Support Provisioning Bot."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


class WebexClient:
    """Thin HTTPS REST client for Webex Teams Bot operations."""

    def __init__(
        self,
        token: str,
        api_base: str = "https://webexapis.com/v1",
        timeout: int = 15,
        http_client: Optional[Any] = None,
    ) -> None:
        if not token:
            raise ValueError("WEBEX_BOT_TOKEN is required.")
        self.token = token
        self.api_base = api_base.rstrip("/")
        self.timeout = timeout
        self._http = http_client

    def _get_http(self) -> Any:
        if self._http is not None:
            return self._http
        import requests  # Imported lazily so offline tests run without requests

        return requests

    @property
    def headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def get_me(self) -> Dict[str, Any]:
        """Fetch authenticated bot profile (personId, emails, displayName)."""
        resp = self._get_http().get(
            f"{self.api_base}/people/me",
            headers=self.headers,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def get_message(self, message_id: str) -> Dict[str, Any]:
        """Fetch a single Webex message by ID (used in Webhook mode)."""
        resp = self._get_http().get(
            f"{self.api_base}/messages/{message_id}",
            headers=self.headers,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def list_messages(
        self, room_id: str, max_items: int = 5, mentioned_only: bool = True
    ) -> List[Dict[str, Any]]:
        """List recent messages in a Webex room (used in Polling mode).

        In Webex group spaces, bot accounts must pass mentionedPeople=me or
        Webex returns HTTP 403 Forbidden for privacy enforcement.
        """
        params: Dict[str, Any] = {"roomId": room_id, "max": max_items}
        if mentioned_only:
            params["mentionedPeople"] = "me"
        resp = self._get_http().get(
            f"{self.api_base}/messages",
            headers=self.headers,
            params=params,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json().get("items", [])

    def send_markdown(self, room_id: str, markdown: str) -> Dict[str, Any]:
        """Post a Markdown-formatted message to a Webex room over HTTPS."""
        resp = self._get_http().post(
            f"{self.api_base}/messages",
            headers=self.headers,
            json={"roomId": room_id, "markdown": markdown},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()
