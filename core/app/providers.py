"""AI can suggest text only. Approval and scheduling are deterministic domain decisions."""

from typing import Protocol


class DraftProvider(Protocol):
    def draft(self, status: str, listing: str, local_time: str) -> str: ...


class TemplateProvider:
    def draft(self, status, listing, local_time):
        text = {
            "pending_approval": "requested, awaiting approval",
            "approved": "approved, awaiting final checks",
            "confirmed": "a local simulation only, no booking was made",
            "cancelled": "cancelled",
            "declined": "declined",
        }[status]
        return f"Viewing for {listing} at {local_time} is {text}."


class ShortProvider:
    def draft(self, status, listing, local_time):
        if status == "confirmed":
            return "Local simulation only. No booking was made."
        return f"{listing} | {local_time} | {status.replace('_', ' ')}"


PROVIDERS: dict[str, DraftProvider] = {
    "template": TemplateProvider(),
    "short": ShortProvider(),
}
