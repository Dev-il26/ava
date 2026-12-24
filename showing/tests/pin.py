"""Verify the exact Git blob bytes used for this disposable lab, even in an exported tree."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PIN = '010ec5395454150324f025ad10f5126d99a39c06'
files = Path(__file__).with_name('core-blobs.txt').read_text().splitlines()
for line in files:
    path, expected = line.split()
    data = (ROOT / path).read_bytes()
    actual = hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()
    if actual != expected:
        raise SystemExit(f'Core pin differs at {path}. Use an unmodified LF checkout of {PIN}.')
print(f'PASS pin {PIN} ({len(files)} Git blobs)')
