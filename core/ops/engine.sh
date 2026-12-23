#!/bin/bash
set -Eeuo pipefail
test -f /etc/ava-core-01
[[ $EUID -eq 0 ]]
umask 077
case "$1" in
  up)
    if docker -H unix:///var/run/docker.sock info >/dev/null 2>&1; then exit 0; fi
    if [[ -f /var/log/ava-engine.log ]]; then mv -f /var/log/ava-engine.log /var/log/ava-engine.previous.log; fi
    exec dockerd --host=unix:///var/run/docker.sock --pidfile=/run/ava-docker.pid \
      --log-driver=local --log-opt max-size=8m --log-opt max-file=3 \
      --log-level=warn > /var/log/ava-engine.log 2>&1
    ;;
  down)
    if [[ -s /run/ava-docker.pid ]]; then
      pid="$(cat /run/ava-docker.pid)"
      [[ "$pid" =~ ^[1-9][0-9]*$ ]] || exit 1
      if [[ -f /proc/$pid/comm && "$(cat "/proc/$pid/comm")" == dockerd ]]; then
        kill -TERM "$pid"
        for _ in {1..60}; do [[ -e /proc/$pid ]] || exit 0; sleep 1; done
        echo 'Daemon is still shutting down. Retry Stop later.' >&2; exit 1
      fi
    fi
    ;;
  *) exit 2 ;;
esac
