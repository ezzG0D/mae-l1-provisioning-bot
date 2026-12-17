"""Main entrypoint for Mae Team (4ITB) L1 Support Provisioning Webex Chatbot.

Supports two runtime modes controlled by BOT_MODE in .env:
- polling (default): Periodically polls WEBEX_ROOM_ID over HTTPS (no ngrok required).
- webhook: Runs a Flask HTTPS/HTTP endpoint to receive live Webex webhook callbacks.
"""

from __future__ import annotations

import logging
import sys
import time
from typing import Set

from src.command_router import CommandRouter
from src.config import AppConfig
from src.netconf_service import NetconfService
from src.webex_client import WebexClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
LOGGER = logging.getLogger("mae-l1-bot")


def _backoff_seconds(exc: Exception, default_sec: int = 10) -> int:
    """Respect Webex Retry-After header on HTTP 429 rate limits."""
    resp = getattr(exc, "response", None)
    if resp is not None and getattr(resp, "status_code", None) == 429:
        retry_after = resp.headers.get("Retry-After")
        if retry_after and str(retry_after).isdigit():
            return max(int(retry_after) + 1, default_sec)
        return 30
    return default_sec


def run_polling_mode(config: AppConfig, webex: WebexClient, router: CommandRouter) -> None:
    """Poll the configured Webex room for new slash commands."""
    if not config.webex_room_id:
        raise ValueError("WEBEX_ROOM_ID must be set in .env when BOT_MODE=polling.")

    me = webex.get_me()
    bot_id = me.get("id")
    bot_name = me.get("displayName", "Mae Team L1 Bot")
    LOGGER.info("Authenticated as %s (%s). Starting polling mode...", bot_name, bot_id)

    seen_ids: Set[str] = set()
    while True:
        try:
            seen_ids = {
                m["id"]
                for m in webex.list_messages(config.webex_room_id, max_items=10)
                if "id" in m
            }
            break
        except KeyboardInterrupt:
            LOGGER.info("Shutting down bot cleanly.")
            return
        except Exception as exc:
            wait_sec = _backoff_seconds(exc, default_sec=10)
            LOGGER.warning("Initial sync rate-limited/error (%s). Retrying in %ss...", exc, wait_sec)
            time.sleep(wait_sec)
    LOGGER.info("Listening for new commands in room %s...", config.webex_room_id)

    while True:
        try:
            messages = webex.list_messages(config.webex_room_id, max_items=10)
            for msg in reversed(messages):
                msg_id = msg.get("id")
                if not msg_id or msg_id in seen_ids:
                    continue
                seen_ids.add(msg_id)
                if msg.get("personId") == bot_id:
                    continue

                sender = msg.get("personEmail", "L1 Technician")
                reply = router.handle_message(msg.get("text", ""), sender=sender)
                if reply:
                    LOGGER.info("Handled command from %s: %s", sender, msg.get("text", ""))
                    webex.send_markdown(config.webex_room_id, reply)
        except KeyboardInterrupt:
            LOGGER.info("Shutting down bot cleanly.")
            break
        except Exception as exc:
            wait_sec = _backoff_seconds(exc, default_sec=config.poll_interval_sec)
            LOGGER.error("Polling error (%s). Backing off %ss...", exc, wait_sec)
            time.sleep(wait_sec)
            continue

        time.sleep(config.poll_interval_sec)


def create_webhook_app(webex: WebexClient, router: CommandRouter):
    """Create a Flask app that handles incoming Webex message webhooks."""
    from flask import Flask, jsonify, request

    app = Flask(__name__)
    me = webex.get_me()
    bot_id = me.get("id")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "mae-l1-provisioning-bot"}), 200

    @app.post("/webhook")
    def webhook():
        payload = request.get_json(silent=True) or {}
        data = payload.get("data", {})
        msg_id = data.get("id")
        if not msg_id or data.get("personId") == bot_id:
            return jsonify({"ignored": True}), 200

        msg = webex.get_message(msg_id)
        room_id = msg.get("roomId")
        sender = msg.get("personEmail", "L1 Technician")
        reply = router.handle_message(msg.get("text", ""), sender=sender)
        if reply and room_id:
            webex.send_markdown(room_id, reply)
        return jsonify({"processed": bool(reply)}), 200

    return app


def main() -> int:
    config = AppConfig.from_env()
    if not config.webex_bot_token:
        LOGGER.error("Missing WEBEX_BOT_TOKEN. Copy .env.example to .env and set your token.")
        return 1

    webex = WebexClient(token=config.webex_bot_token, api_base=config.webex_api_base)
    netconf = NetconfService(
        host=config.netconf_host,
        port=config.netconf_port,
        username=config.netconf_username,
        password=config.netconf_password,
        timeout=config.netconf_timeout,
    )
    router = CommandRouter(netconf_service=netconf)

    if config.bot_mode == "webhook":
        LOGGER.info(
            "Starting Flask webhook server on %s:%s", config.webhook_host, config.webhook_port
        )
        app = create_webhook_app(webex, router)
        app.run(host=config.webhook_host, port=config.webhook_port)
    else:
        run_polling_mode(config, webex, router)
    return 0


if __name__ == "__main__":
    sys.exit(main())
