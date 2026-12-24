"""Offline contract probe. Run with an extracted, trusted Core v0.1 or v0.2 tree."""
import asyncio
import os
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from adapter import Intake
from offline import CONFIG, fixture
import tempfile

root = Path(sys.argv.pop(1)).resolve()
sys.path.insert(0,str(root))
from app import security, models
from fastapi import HTTPException
from starlette.requests import Request

for module in (security, models):
    assert Path(module.__file__).resolve().parent == root / "app"
env = dict(HARBOUR_HOOK=CONFIG["hook"], HARBOUR_OWNER="A"*64,
           CEDAR_HOOK="B"*64, CEDAR_OWNER="C"*64)


async def verify(path, headers, body):
    stream = iter([body[:32],body[32:]])
    async def receive():
        part = next(stream)
        return dict(type="http.request",body=part,more_body=len(part)==32)
    req = Request(dict(type="http", method="POST", path=path,
        headers=[(k.lower().encode(),v.encode()) for k,v in headers.items()]), receive)
    return await security.signed_body(path.split("/")[2], req)


class CoreContract(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.a = Intake(Path(temp.name)/"adapter.db", **CONFIG)
        self.a.receive("Bearer "+CONFIG["bearer"], fixture("correction"))
        self.wire=[]
        self.a.drain_one(lambda *args:self.wire.extend(args) or (503,{}))

    def test_route_and_original_intake(self):
        path,headers,body = self.wire
        assert path == '/v1/harbour/webhooks/viewing'
        self.assertIn('@app.post("/v1/{business}/webhooks/viewing")',
                      (root/"app/main.py").read_text(encoding="utf8"))
        raw=asyncio.run(verify(path,headers,body))
        self.assertEqual(body,raw)
        data=models.Intake.model_validate_json(raw)
        self.assertEqual(data.source,"vapi-adapter")
        self.assertEqual(data.buyer.phone,"+19055550142")
        self.assertEqual(data.listing_ref,"DEMO-UNIT-4")

    def test_invalid_signatures(self):
        path,h,b=self.wire
        for args in [(path,h,b+b" "), (path.replace("harbour","cedar"),h,b),
                     (path,{**h,"X-Ava-Signature":"0"*64},b)]:
            with self.assertRaises(HTTPException) as failure:
                asyncio.run(verify(*args))
            self.assertEqual(failure.exception.status_code,401)

    def test_old_signature_and_retry(self):
        future=int(time.time())+450
        with patch.object(security.time,"time",return_value=future):
            with self.assertRaises(HTTPException) as failure:
                asyncio.run(verify(*self.wire))
            self.assertEqual(failure.exception.status_code,401)
            self.a.clock=lambda:future
            fresh=[]
            self.a.drain_one(lambda *args:fresh.extend(args) or (503,{}))
            self.assertEqual(asyncio.run(verify(*fresh)),self.wire[2])


if __name__=="__main__":
    with patch.dict(os.environ,env,clear=True):
        security.businesses.cache_clear()
        unittest.main()
