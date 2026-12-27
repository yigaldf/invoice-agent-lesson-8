"""Settings read from the environment: .env locally, Railway Variables in production (architecture.md §9)."""
from __future__ import annotations

import os
from dataclasses import dataclass

SECRET_NAMES = (
    "ANTHROPIC_API_KEY",
    "DATABASE_URL",
    "GMAIL_CLIENT_ID",
    "GMAIL_CLIENT_SECRET",
    "GMAIL_REFRESH_TOKEN",
    "S3_ENDPOINT",
    "S3_BUCKET",
    "S3_ACCESS_KEY_ID",
    "S3_SECRET_ACCESS_KEY",
    "APP_PASSWORD",
)


@dataclass(frozen=True)
class Limits:
    """The numbers from spec.md §6. A limit without a number is a wish."""

    daily_budget_usd: float = 1.0
    max_emails_per_run: int = 50
    max_attachment_bytes: int = 10 * 1024 * 1024
    uploads_per_user_per_hour: int = 20


def load_limits(env: dict[str, str] | None = None) -> Limits:
    env = os.environ if env is None else env
    return Limits(daily_budget_usd=float(env.get("DAILY_BUDGET_USD", Limits.daily_budget_usd)))


def missing_secrets(env: dict[str, str] | None = None) -> list[str]:
    """Names that are unset or empty; the service refuses to start if any is missing (lesson 9 health check)."""
    env = os.environ if env is None else env
    return [name for name in SECRET_NAMES if not env.get(name)]
