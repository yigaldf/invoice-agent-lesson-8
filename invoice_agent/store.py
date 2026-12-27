"""Storage interface. InMemoryStore for tests and evals; the Postgres store is #14 (db/schema.sql)."""
from __future__ import annotations


class InMemoryStore:
    def __init__(self) -> None:
        self.invoices: dict[tuple[str, str], dict] = {}
        self.seen: dict[str, str] = {}

    def is_seen(self, message_id: str) -> bool:
        return message_id in self.seen

    def mark_seen(self, message_id: str, decision: str) -> None:
        self.seen[message_id] = decision

    def has(self, key: tuple[str, str]) -> bool:
        return key in self.invoices

    def save(self, key: tuple[str, str], record: dict) -> None:
        self.invoices[key] = record
