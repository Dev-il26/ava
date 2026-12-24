"""In-memory receipt double. Never connects to Core."""
from uuid import uuid4
import secrets
import hmac
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "fixture-config.json").read_text())
CONFIG.update(hook=secrets.token_hex(32), bearer=secrets.token_hex(32))


def fixture(name):
    return (ROOT / "fixtures" / (name + ".json")).read_bytes()


class FakeCore:
    def __init__(self, clock, config=CONFIG):
        self.clock, self.config = clock, config
        self.records, self.calls = {}, set()

    def __call__(self, path, headers, body):
        business = self.config["business"]
        stamp = headers["X-Ava-Timestamp"]
        if path != f"/v1/{business}/webhooks/viewing":
            return 404, {}
        expected = hmac.digest(self.config["hook"].encode(),
                               business.encode()+b"."+stamp.encode()+b"."+body, "sha256").hex()
        if abs(int(self.clock())-int(stamp)) > 300 or not hmac.compare_digest(
                headers["X-Ava-Signature"], expected):
            return 401, {}
        data = json.loads(body)
        event = data["event_id"]
        if event in self.records:
            old, receipt = self.records[event]
            if body != old:
                return 409, {}
            return 200, dict(receipt, duplicate=True)
        if data["call_id"] in self.calls:
            return 409, {}
        self.calls.add(data["call_id"])
        receipt = dict(business=business, appointment_id=str(uuid4()), approval_id=str(uuid4()),
                       customer_id=str(uuid4()), revision=1, status="pending_approval",
                       duplicate=False, customer_created=True)
        self.records[event] = body, receipt
        return 200, receipt


if __name__ == "__main__":
    from tempfile import TemporaryDirectory
    from adapter import Intake
    with TemporaryDirectory() as tmp:
        clock = lambda: 1800000000
        intake = Intake(Path(tmp)/"test.sqlite", clock=clock, **CONFIG)
        core = FakeCore(clock)
        for name in ("draft", "view", "correction", "correction","callback","callback"):
            intake.receive("Bearer "+CONFIG["bearer"], fixture(name))
        intake.drain_one(core)
        for r in intake.queue():
            print(r["call_id"], r["revision"], r["delivery"], r["showing"])
        print("Simulated Core requests", len(core.records))
