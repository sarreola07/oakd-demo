# Setup Walkthrough

This is the exact sequence that worked, written down while it was fresh.
Tested on:

- Dell Precision 5690
- Ubuntu 22.04.5 LTS
- OAK-D Series 2
- USB-C / Thunderbolt 4 cable into a USB-C port on the laptop

## 1. Project folder

```bash
mkdir -p ~/oakd-demo
cd ~/oakd-demo
```

Drop the four scripts (`setup.sh`, `test_oakd_connection.py`,
`oakd_demo.py`, `run.sh`) into this folder.

## 2. Run setup

```bash
chmod +x setup.sh
./setup.sh
```

What this does:

- Installs system packages (`python3-pip`, `python3-dev`, `cmake`, libusb,
  `git`, `build-essential`)
- Installs the udev rule that lets the camera be opened without root
- Creates a Python virtual environment at `~/oakd-env`
- Installs DepthAI, OpenCV, NumPy, and Ultralytics into that venv
- Pre-downloads the YOLOv8 nano weights so the first run is fast

It does **not** run `apt upgrade`; it only installs what's needed.

If your system already has `python3-venv` blocking the install with a
broken-package error, edit `setup.sh` and remove the `python3-venv` line —
the version-specific `python3.10-venv` that's already on the system is what
actually gets used.

After it finishes: **unplug the OAK-D and plug it back in.** The udev rule
only attaches to devices connected after the rule is loaded.

## 3. Test the connection

```bash
source ~/oakd-env/bin/activate
python test_oakd_connection.py
```

A clean run looks like:

```
[1/4] Python version           Python 3.10.12
[2/4] DepthAI library          DepthAI 3.5.0
[3/4] Scanning for OAK-D devices
       Found 1 device(s)
[4/4] Opening device
       Device opened successfully.
       USB speed: UsbSpeed.SUPER
All checks passed.
```

The line you care about most is `USB speed: UsbSpeed.SUPER` — that means
USB 3 (or better). If it says `HIGH`, the camera is on USB 2 and the demo
will run but may be unstable; see
[troubleshooting.md](troubleshooting.md#camera-shows-up-at-usb-2-speed-480m).

## 4. Run the demo

```bash
python oakd_demo.py
```

About 10–30 seconds for the model to load and the device to boot, then a
window opens with the live RGB feed, coloured detection boxes, and per-box
distance overlays.

Inside the window: `q` quits, `s` snapshots, `p` pauses.

## 5. Make it launchable

If you want a desktop icon, see [desktop-icon.md](desktop-icon.md). The
short version: `run.sh` activates the venv and runs the demo;
`oakd-demo.desktop` is a clickable wrapper for `run.sh`.

## After-reboot flow

Once the icon is set up, the day-to-day usage is:

1. Boot the laptop
2. Plug the OAK-D into a USB-C port
3. Wait a few seconds for the camera to enumerate
4. Double-click the **OAK-D Demo** icon on the desktop

The venv at `~/oakd-env`, the udev rules, and the cached model all survive
reboots.
