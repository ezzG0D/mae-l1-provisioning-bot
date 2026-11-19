"""Environment configuration loader for Mae Team L1 Support Provisioning Bot."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv_file(env_path: str = ".env") -> None:
    """Load key=value pairs from a local .env file without overriding existing env vars."""
    path = Path(env_path)
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(frozen=True)
class AppConfig:
    """Centralized runtime settings loaded from environment variables."""

    webex_bot_token: str
    webex_room_id: str
    webex_api_base: str
    bot_mode: str  # "polling" or "webhook"
    poll_interval_sec: int
    webhook_host: str
    webhook_port: int

    netconf_host: str
    netconf_port: int
    netconf_username: str
    netconf_password: str
    netconf_timeout: int

    @classmethod
    def from_env(cls, env_path: str = ".env") -> "AppConfig":
        """Build AppConfig from environment variables (with optional .env fallback)."""
        load_dotenv_file(env_path)
        return cls(
            webex_bot_token=os.getenv("WEBEX_BOT_TOKEN", "").strip(),
            webex_room_id=os.getenv("WEBEX_ROOM_ID", "").strip(),
            webex_api_base=os.getenv(
                "WEBEX_API_BASE", "https://webexapis.com/v1"
            ).rstrip("/"),
            bot_mode=os.getenv("BOT_MODE", "polling").strip().lower(),
            poll_interval_sec=int(os.getenv("POLL_INTERVAL_SEC", "3")),
            webhook_host=os.getenv("WEBHOOK_HOST", "0.0.0.0"),
            webhook_port=int(os.getenv("WEBHOOK_PORT", "5000")),
            netconf_host=os.getenv(
                "NETCONF_HOST", "sandbox-iosxe-latest-1.cisco.com"
            ).strip(),
            netconf_port=int(os.getenv("NETCONF_PORT", "830")),
            netconf_username=os.getenv("NETCONF_USERNAME", "developer").strip(),
            netconf_password=os.getenv("NETCONF_PASSWORD", "C1sco12345").strip(),
            netconf_timeout=int(os.getenv("NETCONF_TIMEOUT", "30")),
        )
