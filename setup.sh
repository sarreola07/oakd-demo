#!/bin/bash
# OAK-D Series 2 Demo Setup - Ubuntu 22.04
# Uses a Python venv to avoid system-wide pip conflicts.

set -e

echo "=================================================="
echo "OAK-D Series 2 Demo Setup (Ubuntu 22.04)"
echo "=================================================="
echo ""

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

ok()   { echo -e "${GREEN}[OK]${NC} $1"; }
info() { echo -e "${YELLOW}[..]${NC} $1"; }
err()  { echo -e "${RED}[!!]${NC} $1"; }

VENV_DIR="$HOME/oakd-env"
# 1. System packages (no automatic upgrade — only what we need)
info "Installing system packages..."
sudo apt update
sudo apt install -y \
    python3-pip \
    python3-dev \
    cmake \
    libusb-1.0-0 \
    libusb-1.0-0-dev \
    git \
    build-essential
ok "System packages ready"

# 2. udev rules for OAK-D USB access
info "Configuring USB permissions for OAK-D..."
sudo tee /etc/udev/rules.d/80-movidius.rules > /dev/null <<'EOF'
SUBSYSTEM=="usb", ATTRS{idVendor}=="03e7", MODE="0666"
EOF
sudo udevadm control --reload-rules
sudo udevadm trigger
ok "USB rules installed (unplug + replug the OAK-D after this finishes)"

# 3. Python venv
if [ ! -d "$VENV_DIR" ]; then
    info "Creating virtual environment at $VENV_DIR..."
    python3 -m venv "$VENV_DIR"
    ok "Virtual environment created"
else
    info "Virtual environment already exists at $VENV_DIR"
fi

# 4. Install Python packages inside the venv
info "Installing Python packages into the venv (this can take a few minutes)..."
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"
pip install --upgrade pip wheel
pip install --upgrade depthai opencv-python numpy ultralytics
ok "Python packages installed"

# 5. Pre-download the YOLOv8 nano weights so the first run isn't slow
info "Pre-downloading YOLOv8 nano weights..."
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
ok "Model cached"

deactivate

echo ""
echo "=================================================="
ok "Setup complete."
echo "=================================================="
echo ""
echo "To use the demo, activate the venv first:"
echo "    source $VENV_DIR/bin/activate"
echo ""
echo "Then run:"
echo "    python test_oakd_connection.py     # confirm camera"
echo "    python oakd_demo.py                # run the live demo"
echo ""
echo "If the OAK-D was plugged in during setup, unplug and replug it now"
echo "so the new udev rules take effect."
echo "=================================================="
