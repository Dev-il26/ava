"""Run-scoped ASGI boundary around the unmodified pinned Showing bridge."""

import os
import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path.cwd()))
from bridge import app

epoch = os.environ.pop("AVA_DESK_EPOCH").encode("ascii")
marker = Path.cwd() / "fixture-active"


async def scoped(scope, receive, send):
    if scope["type"] == "http":
        epochs = [v for k, v in scope["headers"] if k == b"x-ava-run"]
        # A page from another run must not even create a new viewing.
        if epochs != [epoch] or (
            scope["method"] != "GET"
            and marker.exists()
            and (b"x-ava-control", b"fixture-runner") not in scope["headers"]
        ):
            await send(
                {
                    "type": "http.response.start",
                    "status": 409,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"cache-control", b"no-store"),
                    ],
                }
            )
            await send(
                {
                    "type": "http.response.body",
                    "body": b'{"error":"Inactive demo context","confirmed":false}',
                }
            )
            return
    await app(scope, receive, send)


if __name__ == "__main__":
    uvicorn.run(
        scoped, host="127.0.0.1", port=8784, access_log=False, proxy_headers=False
    )
