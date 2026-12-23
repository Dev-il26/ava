#!/bin/bash
# Only run in the dedicated AvaCore01 WSL import. No Windows services or boot jobs.
set -Eeuo pipefail
source /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 && "$(dpkg --print-architecture)" == amd64 && $EUID == 0 ]]
grep -qi microsoft /proc/sys/kernel/osrelease
test -f /etc/ava-core-01
export DEBIAN_FRONTEND=noninteractive
apt-get -o Acquire::Retries=3 update
apt-get install -y --no-install-recommends ca-certificates curl iptables procps
install -d -m 0755 /etc/apt/keyrings
curl --retry 3 -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc.new
chmod 0644 /etc/apt/keyrings/docker.asc.new
mv /etc/apt/keyrings/docker.asc.new /etc/apt/keyrings/docker.asc
cat >/etc/apt/sources.list.d/docker.sources <<'END'
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: noble
Components: stable
Architectures: amd64
Signed-By: /etc/apt/keyrings/docker.asc
END
apt-get -o Acquire::Retries=3 update
apt-get install -y --no-install-recommends docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
apt-get clean
docker --version
docker compose version
dpkg-query -W docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin > /etc/ava-installed-versions
