#!/usr/bin/env bash
# From the project folder on the PC:  bash deploiement/deployer.sh <ip> [user] [site]
# With "site" as third argument, only the code and pages are sent: the large data files already on the server are kept.
# Rebuilds hebergement/, sends it with the tunnel credentials, and runs installer_serveur.sh on the server.
set -euo pipefail
IP="$1"; UTIL="${2:-ubuntu}"; MODE="${3:-tout}"; CLE=~/.ssh/relief_serveur
SANS=""; [ "$MODE" = site ] && SANS="--exclude=*.parquet"
cd "$(dirname "$0")/.."
python preparer_hebergement.py
tar -czf deploiement/relief.tar.gz -C hebergement $SANS --exclude=donnees/essais_gratuits.json --exclude=donnees/demandes_etude.json .
ssh -i $CLE -o StrictHostKeyChecking=accept-new "$UTIL@$IP" 'mkdir -p ~/relief-deploiement'
scp -i $CLE deploiement/relief.tar.gz deploiement/installer_serveur.sh "$UTIL@$IP:relief-deploiement/"
[ "$MODE" = site ] || scp -i $CLE ~/.cloudflared/244291cc-7b47-4360-abb8-93a61dca9eee.json "$UTIL@$IP:relief-deploiement/tunnel.json"
ssh -i $CLE "$UTIL@$IP" 'sudo bash ~/relief-deploiement/installer_serveur.sh && rm -f ~/relief-deploiement/relief.tar.gz'
rm -f deploiement/relief.tar.gz
