#!/usr/bin/env bash
set -euo pipefail

# 1-command Ubuntu/Debian 24/7 server setup for fb_auto_clipper
sudo apt-get update -y
sudo apt-get install -y ffmpeg python3 python3-pil python3-pip fonts-noto-core fonts-thai-tlwg

# Always install latest yt-dlp so YouTube changes don't break downloads
sudo pip3 install --break-system-packages -U yt-dlp || pip3 install -U yt-dlp

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ ! -f "$SCRIPT_DIR/.env" ]; then
  cp "$SCRIPT_DIR/config.example.env" "$SCRIPT_DIR/.env"
  echo "[INFO] Created .env from config.example.env — please edit .env with your keys!"
fi

echo ""
echo "=== Setup Complete! ==="
echo "1. Edit your keys & channels:   nano $SCRIPT_DIR/.env"
echo "2. Drop your Thai font (.ttf) into: $SCRIPT_DIR/fonts/"
echo "3. Test 1 video first:          python3 $SCRIPT_DIR/run_pipeline.py --once"
echo "4. Enable 24/7 systemd service:"
echo "   sudo cp -r $SCRIPT_DIR /opt/fb_auto_clipper"
echo "   sudo cp /opt/fb_auto_clipper/fb-auto-clipper.service /etc/systemd/system/"
echo "   sudo systemctl daemon-reload && sudo systemctl enable --now fb-auto-clipper"
echo "   sudo journalctl -u fb-auto-clipper -f"
