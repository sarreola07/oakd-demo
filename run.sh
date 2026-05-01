#!/bin/bash
set -e
cd "$(dirname "$(readlink -f "$0")")"

if [ ! -d "$HOME/oakd-env" ]; then
    echo "Virtual environment not found at ~/oakd-env. Run setup.sh first."
    read -p "Press Enter to close..."
    exit 1
fi

source "$HOME/oakd-env/bin/activate"
python oakd_demo.py

echo
read -p "Press Enter to close..."

