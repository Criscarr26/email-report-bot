"""Settings, read from environment variables or a local .env file."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent

# Matching ignores case and accents, so "notificacion" also matches "Notificación"
UNIVERSITY_KEYWORDS = ["universidad", "university", "campus", "clase", "class", "tarea", "assignment", "examen", "exam"]
NOTIFICATION_KEYWORDS = ["notificacion", "notification", "alert", "alerta", "update"]


class ConfigError(ValueError):
    """A setting has a value that cannot be used."""


def _flag(env, name, default):
    value = env.get(name, "").strip().lower()
    if not value:
        return default
    if value in ("true", "1", "yes"):
        return True
    if value in ("false", "0", "no"):
        return False
    raise ConfigError(f"{name} must be true or false, not {value!r}")


def _integer(env, name, default):
    value = env.get(name, "").strip()
    if not value:
        return default
    if not value.isdigit() or int(value) == 0:
        raise ConfigError(f"{name} must be a positive whole number, not {value!r}")
    return int(value)


@dataclass(frozen=True)
class Account:
    """One IMAP mailbox."""
    source: str
    email: str
    password: str = field(repr=False)  # never shown in logs or tracebacks
    host: str = ""
    port: int = 993
    use_ssl: bool = True

    @property
    def ready(self):
        return bool(self.email and self.password)


@dataclass(frozen=True)
class Delivery:
    """Optional SMTP delivery of the finished report."""
    to: str
    user: str
    password: str = field(repr=False)
    host: str = "smtp.gmail.com"
    port: int = 587
    use_tls: bool = True


@dataclass(frozen=True)
class Settings:
    outlook: Account
    gmail: Account
    personal_sender: str
    include_notifications: bool
    output_dir: Path
    limit: int
    delivery: "Delivery | None"


def load_settings(env=None):
    """Build the settings from `env`, or from the process environment plus .env."""
    if env is None:
        load_dotenv(BASE_DIR / ".env")
        env = os.environ
    delivery = None
    if env.get("REPORT_TO", "").strip():
        delivery = Delivery(
            to=env["REPORT_TO"].strip(),
            user=env.get("SMTP_USER", "") or env.get("GMAIL_EMAIL", ""),
            password=env.get("SMTP_PASSWORD", "") or env.get("GMAIL_APP_PASSWORD", ""),
            host=env.get("SMTP_HOST", "") or "smtp.gmail.com",
            port=_integer(env, "SMTP_PORT", 587),
            use_tls=_flag(env, "SMTP_TLS", True),
        )
    return Settings(
        outlook=Account("outlook", env.get("OUTLOOK_EMAIL", ""), env.get("OUTLOOK_PASSWORD", ""),
                        env.get("OUTLOOK_IMAP_HOST", "") or "outlook.office365.com",
                        _integer(env, "OUTLOOK_IMAP_PORT", 993), _flag(env, "OUTLOOK_IMAP_SSL", True)),
        gmail=Account("gmail", env.get("GMAIL_EMAIL", ""), env.get("GMAIL_APP_PASSWORD", ""),
                      env.get("GMAIL_IMAP_HOST", "") or "imap.gmail.com",
                      _integer(env, "GMAIL_IMAP_PORT", 993), _flag(env, "GMAIL_IMAP_SSL", True)),
        # MOM_EMAIL is the original name of this setting and still works
        personal_sender=(env.get("PERSONAL_SENDER", "") or env.get("MOM_EMAIL", "")).strip(),
        include_notifications=_flag(env, "INCLUDE_NOTIFICATIONS", True),
        output_dir=Path(env.get("REPORT_OUTPUT_DIR", "") or BASE_DIR / "reports"),
        limit=_integer(env, "FETCH_LIMIT", 50),
        delivery=delivery,
    )
