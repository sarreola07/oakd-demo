#!/usr/bin/env python3
"""
OAK-D Series 2 — Connection Test
Run this BEFORE the demo to confirm the camera is wired up correctly.
"""

import sys

print("=" * 60)
print("OAK-D Series 2 — Connection Test")
print("=" * 60)

# 1. Python
print("\n[1/4] Python version")
v = sys.version_info
print(f"     Python {v.major}.{v.minor}.{v.micro}")
if v < (3, 8):
    print("     ! Python 3.8+ recommended")

# 2. DepthAI import
print("\n[2/4] DepthAI library")
try:
    import depthai as dai
    print(f"     DepthAI {dai.__version__}")
except ImportError:
    print("     X DepthAI not installed.")
    print("       Did you activate the venv?  source ~/oakd-env/bin/activate")
    sys.exit(1)

# 3. Device discovery
print("\n[3/4] Scanning for OAK-D devices")
try:
    devices = dai.Device.getAllAvailableDevices()
except AttributeError:
    # Older API name
    devices = dai.Device.getAvailableDevices()

if not devices:
    print("     X No OAK-D found.")
    print("       - Use a USB 3.x port (the blue one), not USB 2.")
    print("       - Try: lsusb | grep 03e7")
    print("       - If udev rules were just installed, unplug + replug the camera.")
    sys.exit(1)

print(f"     Found {len(devices)} device(s):")
for d in devices:
    # Different DepthAI versions expose different attributes; print what we can.
    name = getattr(d, "name", "OAK device")
    state = getattr(d, "state", "?")
    mxid = getattr(d, "getMxId", lambda: getattr(d, "mxid", "?"))()
    print(f"       - name={name}  state={state}  mxid={mxid}")

# 4. Open the device and read basic info
print("\n[4/4] Opening device")
try:
    with dai.Device() as device:
        print("     Device opened successfully.")

        # MxID — the chip's unique serial.
        try:
            print(f"     MxId: {device.getMxId()}")
        except Exception:
            pass

        # Connected cameras / sensors. The method name varies across versions,
        # so try a couple before giving up — we don't want a typo to fail the test.
        sensors = None
        for fn in ("getCameraSensorNames", "getConnectedCameraFeatures",
                   "getConnectedCameras"):
            if hasattr(device, fn):
                try:
                    sensors = getattr(device, fn)()
                    print(f"     Sensors ({fn}):")
                    for s in sensors:
                        print(f"       - {s}")
                    break
                except Exception as e:
                    print(f"     ({fn} failed: {e})")
        if sensors is None:
            print("     (could not enumerate sensors on this DepthAI version — not fatal)")

        # USB speed is a useful signal for performance issues later.
        try:
            print(f"     USB speed: {device.getUsbSpeed()}")
        except Exception:
            pass

except Exception as e:
    print(f"     X Failed to open device: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("All checks passed. You're ready to run oakd_demo.py")
print("=" * 60)
