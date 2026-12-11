#!/usr/bin/env bash
# Installs or updates Relief on an Ubuntu server. Run as root from the folder holding:
#   relief.tar.gz (the hebergement/ package) and, on first install, tunnel.json (Cloudflare tunnel credentials)
# The public site listens on 127.0.0.1:7860 behind the firewall; only the Cloudflare tunnel reaches it.
set -euo pipefail
TUNNEL=244291cc-7b47-4360-abb8-93a61dca9eee
ICI="$(cd "$(dirname "$0")" && pwd)"
export DEBIAN_FRONTEND=noninteractive

apt-get update -q
apt-get install -y -q python3-venv python3-pip ufw curl ca-certificates unattended-upgrades

# French time: the activity dashboard and the study requests are dated in Paris time
timedatectl set-timezone Europe/Paris

# Swap, so a memory peak does not kill the server on a small VPS
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  grep -q /swapfile /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# Firewall: SSH only; the site is never exposed directly
ufw allow OpenSSH >/dev/null
ufw --force enable >/dev/null

# Application: data files written by visitors (essais_gratuits.json, demandes_etude.json, map tiles) are kept across updates
id relief >/dev/null 2>&1 || useradd --system --home /opt/relief --shell /usr/sbin/nologin relief
mkdir -p /opt/relief/app
tar -xzf "$ICI/relief.tar.gz" -C /opt/relief/app
[ -d /opt/relief/venv ] || python3 -m venv /opt/relief/venv
/opt/relief/venv/bin/pip install -q --upgrade pip
/opt/relief/venv/bin/pip install -q -r /opt/relief/app/requirements.txt
chown -R relief:relief /opt/relief

cat > /etc/systemd/system/relief.service <<UNIT
[Unit]
Description=Relief public site
After=network-online.target
Wants=network-online.target

[Service]
User=relief
WorkingDirectory=/opt/relief/app
Environment=RELIEF_PUBLIC=1 RELIEF_BPE=/opt/relief/app/donnees PORT=7860 PYTHONIOENCODING=utf8
ExecStart=/opt/relief/venv/bin/python interface.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT

# Cloudflare tunnel, same tunnel as before: relief.city and www.relief.city
if ! command -v cloudflared >/dev/null; then
  mkdir -p /usr/share/keyrings
  curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg -o /usr/share/keyrings/cloudflare-main.gpg
  echo 'deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main' > /etc/apt/sources.list.d/cloudflared.list
  apt-get update -q && apt-get install -y -q cloudflared
fi
mkdir -p /etc/cloudflared
PREMIERE=0; if [ -f "$ICI/tunnel.json" ]; then PREMIERE=1; install -m 600 "$ICI/tunnel.json" /etc/cloudflared/$TUNNEL.json; fi
cat > /etc/cloudflared/config.yml <<CONF
tunnel: $TUNNEL
credentials-file: /etc/cloudflared/$TUNNEL.json
ingress:
  - hostname: relief.city
    service: http://127.0.0.1:7860
  - hostname: www.relief.city
    service: http://127.0.0.1:7860
  - service: http_status:404
CONF
[ -f /etc/systemd/system/cloudflared.service ] || cloudflared service install

systemctl daemon-reload
systemctl enable --now relief
systemctl restart relief
[ "$PREMIERE" = 1 ] && systemctl restart cloudflared
rm -f "$ICI/tunnel.json"
echo "Installation terminée"
