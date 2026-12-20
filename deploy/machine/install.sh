#!/bin/bash
# Set up or refresh the Honest Alpha machine. Safe to run again.
# Run as root on the machine, from a copy of this folder:  sudo ./install.sh
#
# Installs Docker, swap, the container firewall rule, the scripts and the update timer.
# Leaves secrets (env/), settings (.env) and data (/var/lib/honest-alpha) alone.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=/opt/honest-alpha
data=/var/lib/honest-alpha

if ! command -v docker >/dev/null || ! docker compose version >/dev/null 2>&1 || ! command -v git >/dev/null; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq docker.io docker-compose-v2 git
fi
systemctl enable --now docker >/dev/null 2>&1

# Swap is a safety margin on a 2 GB machine.
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
  echo 'vm.swappiness=10' > /etc/sysctl.d/90-swap.conf && sysctl -q -p /etc/sysctl.d/90-swap.conf
fi

mkdir -p "$root/bin" "$root/env" "$root/release" "$data/prepared" "$data/runs" "$data/database"
chown 1000:1000 "$data/prepared" "$data/runs"
chown 999:999 "$data/database"
chmod 750 "$root" && chmod 700 "$root/env"
install -m 755 "$here"/bin/* "$root/bin/"
install -m 644 "$here"/systemd/* /etc/systemd/system/
[ -f "$root/release/compose.yaml" ] || install -m 644 "$here/compose.yaml" "$root/release/compose.yaml"
systemctl daemon-reload
systemctl enable ha-container-egress-block.service >/dev/null 2>&1
systemctl restart ha-container-egress-block.service
systemctl enable --now ha-update.timer >/dev/null 2>&1

missing=0
for file in .env env/db.env env/runtime.env env/ti.env env/model.env; do
  [ -f "$root/$file" ] || { echo "missing: $root/$file (see README.md)"; missing=1; }
done
[ $missing = 1 ] || echo "installed; settings and secrets are in place"
