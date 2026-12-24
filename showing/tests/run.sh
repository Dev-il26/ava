#!/bin/sh
# Run from any directory. The optional argument is the path to the original Core ZIP.
set -eu
if [ "$#" -gt 0 ]; then
  case "$1" in /*) core=$1 ;; *) core="$PWD/$1" ;; esac
fi
cd "$(dirname "$0")/.."
node --version
node build.js
(cd standalone && node test.js && node test-ui.js)
node tests/integration.js
if [ -n "${core:-}" ]; then
  python3 tests/core_source.py "$core"
else
  echo "SKIP Python source comparison. Supply the original Ava-Core-v0.1.zip as argument one."
fi
