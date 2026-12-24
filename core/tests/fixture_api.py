"""Disposable loopback ASGI harness for legacy tests. Never used by app.main."""

import os
from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

import uvicorn

from app import provider_gate as gate


class FixtureRegistry(dict):
    def get(self, key, default=None):
        business, role, scope = key
        if business not in ("harbour", "cedar") or not scope:
            return None

        def read(binding):
            if binding.business != business or scope != (
                binding.realtor if role == "realtor_calendar" else binding.listing_ref
            ):
                return None
            now = datetime.now(UTC)
            return gate.Evidence(
                role,
                "fictional-" + role,
                str(uuid4()),
                binding,
                gate.EXPECTED[role],
                now,
                now + timedelta(minutes=2),
                travel_verified=True,
            )

        return gate.Authority("fictional-" + role, read)


if __name__ == "__main__":
    if (
        os.getenv("AVA_DISPOSABLE_FIXTURES") != "yes"
        or os.getenv("AVA_DB_HOST") != "127.0.0.1"
    ):
        raise SystemExit("Requires disposable loopback database")
    with patch.object(gate, "AUTHORITIES", FixtureRegistry()):
        uvicorn.run(
            "app.main:app",
            host="127.0.0.1",
            port=8000,
            access_log=False,
            proxy_headers=False,
        )
