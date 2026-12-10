#!/usr/bin/env bash
# 🔑 Turn on Option C: paste the Anthropic API key once. No restart needed.
#
# Ren, from PowerShell:
#   ssh -t thereny@192.168.4.200 bash /mnt/win-d/Ace/Websites/advocate/api/set_key.sh
# then paste the key when it asks (it won't show on screen) and press Enter.
#
# The key goes to /home/Ace/advocate-api/anthropic.env on the Consortium,
# readable only by this user, never into git and never onto D:.
set -euo pipefail
KEY_FILE=/home/Ace/advocate-api/anthropic.env
mkdir -p "$(dirname "$KEY_FILE")"
read -rsp "Paste the Anthropic API key, then press Enter: " KEY; echo
[ -n "$KEY" ] || { echo "No key pasted; nothing changed."; exit 1; }
read -rp "Workspace ID (only if the key needs one; usually just press Enter): " WS
umask 077
{
  echo "ANTHROPIC_API_KEY=$KEY"
  if [ -n "$WS" ]; then echo "ANTHROPIC_WORKSPACE_ID=$WS"; fi
} > "$KEY_FILE.tmp"
mv "$KEY_FILE.tmp" "$KEY_FILE"
chmod 600 "$KEY_FILE"
unset KEY
echo "Saved. Option C status:"
curl -s http://127.0.0.1:4996/api/status; echo
