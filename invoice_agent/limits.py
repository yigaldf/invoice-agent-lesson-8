"""The three limit layers from architecture.md §8: users -> us, us -> wallet (us -> model is the SDK's retry)."""
from __future__ import annotations

from collections import defaultdict, deque

# USD per 1M tokens (input, output), Anthropic list prices as of 2026-12. Check before trusting a bill.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
}


def call_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    price_in, price_out = PRICES[model]
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000


class BudgetExceeded(Exception):
    """Raised before a model call that the day's budget no longer allows."""


class DailyBudget:
    """Counts the day's spend from each call's usage and stops at the cap (spec.md §6: $1/day)."""

    def __init__(self, cap_usd: float, spent_usd: float = 0.0) -> None:
        self.cap_usd = cap_usd
        self.spent_usd = spent_usd
        self.input_tokens = 0
        self.output_tokens = 0

    def check(self) -> None:
        if self.spent_usd >= self.cap_usd:
            raise BudgetExceeded(f"daily budget ${self.cap_usd:.2f} reached (spent ${self.spent_usd:.4f})")

    def record(self, model: str, input_tokens: int, output_tokens: int) -> float:
        cost = call_cost(model, input_tokens, output_tokens)
        self.spent_usd += cost
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        return cost


def check_attachment(size_bytes: int, max_bytes: int) -> str | None:
    """Returns a rejection reason, or None when the file may go to the model."""
    if size_bytes <= 0:
        return "empty attachment"
    if size_bytes > max_bytes:
        return f"attachment {size_bytes / 1_048_576:.1f} MB is over the {max_bytes / 1_048_576:.0f} MB limit"
    return None


class HourlyRateLimiter:
    """Manual uploads per user per rolling hour (spec.md §6: 20/hour)."""

    def __init__(self, limit: int, window_seconds: int = 3600) -> None:
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, user: str, now: float) -> bool:
        hits = self._hits[user]
        while hits and now - hits[0] >= self.window:
            hits.popleft()
        if len(hits) >= self.limit:
            return False
        hits.append(now)
        return True
