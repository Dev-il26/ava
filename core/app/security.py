import hashlib
import hmac
import time

from fastapi import HTTPException, Request

from .config import businesses


def authorize(business: str, request: Request) -> None:
    keys = businesses().get(business)
    value = request.headers.get("authorization", "")
    if not keys or not hmac.compare_digest(
        value.encode(), ("Bearer " + keys.owner).encode()
    ):
        raise HTTPException(401, "Invalid business credentials")


async def signed_body(business: str, request: Request) -> bytes:
    if any(
        len(request.headers.getlist(h)) != 1
        for h in ("x-ava-timestamp", "x-ava-signature")
    ):
        raise HTTPException(401, "One signature and timestamp required")
    if (
        request.headers.get("content-type", "").split(";")[0].strip()
        != "application/json"
    ):
        raise HTTPException(415, "JSON required")
    keys = businesses().get(business)
    stamp = request.headers.get("x-ava-timestamp", "")
    signature = request.headers.get("x-ava-signature", "")
    if (
        not keys
        or not stamp.isascii()
        or not stamp.isdecimal()
        or len(stamp) > 12
        or abs(int(time.time()) - int(stamp)) > 300
    ):
        raise HTTPException(401, "Invalid signature or time")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 16384:
            raise HTTPException(413, "Payload too large")
        body.extend(chunk)
    signed = (business + "." + stamp + ".").encode() + body
    want = hmac.new(keys.hook.encode(), signed, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature.encode(), want.encode()):
        raise HTTPException(401, "Invalid signature or time")
    return bytes(body)
