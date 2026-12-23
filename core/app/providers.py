"""AI can suggest text only. Approval and scheduling are deterministic domain decisions."""

from typing import Protocol


class DraftProvider(Protocol):
    def draft(self, status: str, listing: str, local_time: str) -> str: ...


class TemplateProvider:
    def draft(self, status, listing, local_time):
        text = {
            "pending_approval": "requested, awaiting approval",
            "approved": "approved, awaiting final checks",
            "confirmed": "confirmed",
            "cancelled": "cancelled",
            "declined": "declined",
        }[status]
        return f"Viewing for {listing} at {local_time} is {text}."


class ShortProvider:
    def draft(self, status, listing, local_time):
        return f"{listing} | {local_time} | {status.replace('_', ' ')}"


PROVIDERS: dict[str, DraftProvider] = {
    "template": TemplateProvider(),
    "short": ShortProvider(),
}


def available(conn, business, row):
    # The fixture supplies blocked times. A unique DB index is the final concurrency guard.
    config = conn.execute(
        "SELECT provider,settings FROM integration_configs WHERE business_id=%s AND kind='calendar'",
        (business,),
    ).fetchone()
    if not config or config["provider"] != "fixture":
        return False
    return row["starts_at"].isoformat() not in config["settings"].get("blocked_utc", [])
