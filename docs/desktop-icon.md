# Clickable Desktop Icon

Goal: double-click an icon on the desktop, the demo opens.

## Prerequisites

- The demo runs successfully via `python oakd_demo.py` from inside the venv
- `~/oakd-demo/run.sh` exists and is executable

If `run.sh` doesn't exist yet:

```bash
nano ~/oakd-demo/run.sh
```

Paste:

```bash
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
```

Save (`Ctrl+O`, Enter, `Ctrl+X`), then:

```bash
chmod +x ~/oakd-demo/run.sh
```

Test it from a terminal — `~/oakd-demo/run.sh` should open the demo
window. Don't proceed until that works; the icon is just a wrapper around
this script, so if the script fails the icon will too.

## Create the icon

Replace `ubu` with your username if different.

```bash
cat > ~/Desktop/oakd-demo.desktop << 'EOF'
[Desktop Entry]
Type=Application
Name=OAK-D Demo
Comment=Live object detection and distance measurement
Exec=/home/ubu/oakd-demo/run.sh
Path=/home/ubu/oakd-demo
Terminal=true
Icon=camera-web
Categories=Utility;Graphics;
StartupNotify=false
EOF

chmod +x ~/Desktop/oakd-demo.desktop
gio set ~/Desktop/oakd-demo.desktop metadata::trusted true
```

Three things happening here:

1. The `.desktop` file is the GNOME shortcut format — it tells the desktop
   what to run, what name to show, what icon to use.
2. `chmod +x` makes the file executable.
3. `gio set ... trusted true` is the part most tutorials miss. Without it,
   modern GNOME shows the icon as a generic file with a "?" mark and won't
   run it on double-click.

## Make it appear

Right-click an empty area of the desktop and pick **Refresh Display** if
the option exists. Otherwise log out and log back in.

## First click

GNOME may show a one-time dialog: "Untrusted application launcher" with
**Trust and Launch**. Click that. After this first run it just works.

When you double-click:

1. A terminal window opens
2. It prints `Loading yolov8n.pt...` then `Model loaded.`
3. Then `Connecting to OAK-D...`
4. After ~10–20 seconds, the demo window opens with the live feed
5. Press `q` in the demo window when done; the terminal asks
   `Press Enter to close...` — press Enter to dismiss it

## Same icon in the Activities menu

Same file, different location:

```bash
cp ~/Desktop/oakd-demo.desktop ~/.local/share/applications/
update-desktop-database ~/.local/share/applications/ 2>/dev/null || true
```

Now press the Super key, type "OAK", and the entry appears in the menu.
