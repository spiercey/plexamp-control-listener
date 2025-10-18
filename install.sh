#!/bin/bash
set -e

APP_NAME="plexamp-control"
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
SERVICE_FILE="$APP_DIR/${APP_NAME}.service"
VENV_DIR="$APP_DIR/venv"

echo "Installing $APP_NAME..."

# Update system
sudo apt update
sudo apt install -y python3-venv python3-pip

# Create virtual environment if missing
if [ ! -d "$VENV_DIR" ]; then
  echo "Creating virtual environment..."
  python3 -m venv "$VENV_DIR"
fi

# Activate venv and install deps
echo "Installing Python dependencies..."
"$VENV_DIR/bin/pip" install --upgrade pip
"$VENV_DIR/bin/pip" install pyserial

# Patch systemd service to use venv
TMP_SERVICE="/tmp/${APP_NAME}.service"
cp "$SERVICE_FILE" "$TMP_SERVICE"
sed -i "s|ExecStart=.*|ExecStart=$VENV_DIR/bin/python $APP_DIR/${APP_NAME}.py|" "$TMP_SERVICE"

# Install systemd service
echo "Installing systemd service..."
sudo cp "$TMP_SERVICE" /etc/systemd/system/${APP_NAME}.service

# Reload systemd and enable service
echo "Enabling service..."
sudo systemctl daemon-reload
sudo systemctl enable ${APP_NAME}.service
sudo systemctl restart ${APP_NAME}.service

echo "$APP_NAME installed and running!"
echo "Check logs with: journalctl -fu ${APP_NAME}.service"
