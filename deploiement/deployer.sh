#!/usr/bin/env bash
# From the project folder on the PC:  bash deploiement/deployer.sh <ip> [user]
# Rebuilds hebergement/, sends it with the tunnel credentials, and runs installer_serveur.sh on the server.
set -euo pipefail
IP="$1"; UTIL="${2:-ubuntu}"; CLE=~/.ssh/relief_serveur
cd "$(dirname "$0")/.."
python preparer_hebergement.py
tar -czf deploiement/relief.tar.gz -C hebergement --exclude=donnees/essais_gratuits.json --exclude=donnees/demandes_etude.json .
ssh -i $CLE -o StrictHostKeyChecking=accept-new "$UTIL@$IP" 'mkdir -p ~/relief-deploiement'
scp -i $CLE deploiement/relief.tar.gz deploiement/installer_serveur.sh "$UTIL@$IP:relief-deploiement/"
scp -i $CLE ~/.cloudflared/244291cc-7b47-4360-abb8-93a61dca9eee.json "$UTIL@$IP:relief-deploiement/tunnel.json"
ssh -i $CLE "$UTIL@$IP" 'sudo bash ~/relief-deploiement/installer_serveur.sh && rm -f ~/relief-deploiement/relief.tar.gz'
rm -f deploiement/relief.tar.gz
