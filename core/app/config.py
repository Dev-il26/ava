"""Only the API process gets the two business keys. Never log environment values."""

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True, repr=False)
class Keys:
    owner: str
    hook: str


@lru_cache
def businesses() -> dict[str, Keys]:
    keys = {}
    for slug in ("harbour", "cedar"):
        prefix = slug.upper()
        keys[slug] = Keys(os.environ[prefix + "_OWNER"], os.environ[prefix + "_HOOK"])
    values = [s for k in keys.values() for s in (k.owner, k.hook)]
    if len(set(values)) != len(values) or any(
        len(t) < 32 or not t.isascii() for t in values
    ):
        raise RuntimeError("Configure distinct random keys for every business and role")
    return keys
