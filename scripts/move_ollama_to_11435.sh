#!/usr/bin/env bash
set -euo pipefail

PORT="${1:-11435}"

echo "This script will set OLLAMA_HOST=127.0.0.1:${PORT} for the systemd 'ollama' service."
echo "You need sudo access."

sudo systemctl edit ollama <<EOF
[Service]
Environment="OLLAMA_HOST=127.0.0.1:${PORT}"
EOF

sudo systemctl daemon-reload
sudo systemctl restart ollama

echo "Ollama restarted. Test:"
echo "  curl -s http://127.0.0.1:${PORT}/api/tags | head"
