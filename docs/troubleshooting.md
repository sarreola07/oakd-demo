# Troubleshooting

Every issue I actually hit during setup, and what fixed it. In the order
they came up.

## `setup.sh` errors with "held broken packages" on `python3-venv`

What you see:

```
The following packages have unmet dependencies:
 python3-venv : Depends: python3 (= 3.10.6-1~22.04) but
                3.10.6-1~22.04.1 is to be installed
E: Unable to correct problems, you have held broken packages.
```

**Cause:** the `python3-venv` meta-package depends on a slightly older
Python than what's currently installed. Apt refuses to mix versions.

**Fix:** the version-specific `python3.10-venv` is already installed on
your system (check with `apt-cache policy python3.10-venv`). Just remove
the `python3-venv \` line from `setup.sh` and re-run. The venv will work.

Don't run `apt --fix-broken install` — it can cascade into a system-wide
Python upgrade, which is a much bigger change than you wanted.

## DepthAI script fails with `PresetMode has no attribute 'HIGH_DENSITY'`

**Cause:** DepthAI 3.x renamed the stereo presets. The v2 names are gone.

**Fix:** v3 uses `DEFAULT`, `DENSITY`, `ACCURACY`, `FACE`, `HIGH_DETAIL`,
`ROBOTICS`, `FAST_DENSITY`, `FAST_ACCURACY`. Either pass `DENSITY` (the
v3 equivalent of v2's `HIGH_DENSITY`) or skip `setDefaultProfilePreset`
entirely — the default is fine for object-detection demos.

## DepthAI script fails with `module 'depthai.node' has no attribute 'XLinkOut'`

**Cause:** DepthAI 3.x removed `XLinkOut` nodes entirely. The v2 pattern
of "create an XLinkOut node, link your output into it, then queue from
the device" no longer exists.

**Fix:** v3 lets you call `.createOutputQueue()` directly on any node's
output. No XLinkOut nodes needed. Also use `Camera.build()` instead of
`ColorCamera`/`MonoCamera`, and `StereoDepth.build(autoCreateCameras=True)`
to skip manual mono-camera wiring.

See [depthai-v3-notes.md](depthai-v3-notes.md) for the full migration.

## Pipeline crashes with `Disparity/depth width must be multiple of 16`

What you see:

```
[StereoDepth(1)] [error] Disparity/depth width must be multiple of 16,
but RGB camera width is 1352. Set output size explicitly using
'setOutputSize(width, height)'.
```

**Cause:** the RGB camera resolves to a sensor mode whose width isn't a
multiple of 16, but the stereo block requires multiple-of-16 widths.

**Fix:** call `stereo.setOutputSize(W, H)` explicitly with values that
are multiples of 16. `640 x 400` works. `416 x 256` also works. Do this
*after* `stereo.build(...)` and before `pipeline.start()`.

## Camera shows up at USB 2 speed (480M)

What you see in `lsusb -t`:

```
|__ Port N: Dev N, Class=Vendor Specific Class, Driver=, 480M
```

This is **probably a false alarm.** The OAK-D enumerates in two stages:

1. It first appears as a Movidius MyriadX bootloader at USB 2 speed
2. Once your script uploads firmware, it re-enumerates as a Luxonis
   Device at SuperSpeed (USB 3)

`lsusb -t` between runs catches stage 1 and looks alarming. The truth is
in `dmesg` or in the connection-test output:

```bash
sudo dmesg | tail -30
```

Look for two consecutive enumerations — first `idProduct=2485 Movidius
MyriadX` at high-speed, then `idProduct=f63b Luxonis Device` at
SuperSpeed. If you see both, you're fine.

The connection test (`test_oakd_connection.py`) prints
`USB speed: UsbSpeed.SUPER` if the device opens at USB 3. Trust that
over `lsusb -t`.

## Demo hangs at "Connecting to OAK-D..."

If it sits there for more than 60 seconds with no window and no crash,
something is genuinely wrong. Three things to try in order:

1. **Wait longer.** First-run model uploads can take a full minute over
   USB. If you Ctrl+C too early you'll never see it succeed.
2. **Run the connection test** (`python test_oakd_connection.py`). If
   that passes, the device is openable; the demo pipeline is the problem.
   If that hangs too, the device is in a bad state — unplug, wait 30
   seconds for capacitors to drain, replug.
3. **Reduce the pipeline.** Drop `PREVIEW_W, PREVIEW_H` to `416, 256`
   and `FPS` to `15`. If that runs but `640, 400` at 30 fps doesn't,
   you're hitting a USB or thermal limit.

## "Device has crashed" mid-run

What you see:

```
[depthai] [error] Device with id ... has crashed.
Crash dump logs are stored in: .../crashdumps/.../crash_dump.json
```

**Cause is almost always one of:**

- Pipeline asks for more bandwidth than the USB connection can carry
  (especially on USB 2)
- Resolution mismatch (see "Disparity/depth width must be multiple of 16"
  above)
- Bad USB cable

**Things to try:**

- Check `lsusb -t` and `sudo dmesg | tail -30` to confirm the camera
  enumerated at SuperSpeed
- Drop resolution and FPS in the demo
- Try a different USB cable; many USB-C cables that look identical are
  wired for charging only
- Read the crash dump: `cat <path-from-the-error>/crash_dump.json`

## QFontDatabase warnings

```
QFontDatabase: Cannot find font directory .../cv2/qt/fonts.
```

**Ignore.** OpenCV's bundled Qt looking for fonts that aren't there.
Cosmetic. The demo runs fine.

## Desktop icon shows as a "?" or text file

**Cause:** GNOME doesn't trust the launcher.

**Fix:**

```bash
chmod +x ~/Desktop/oakd-demo.desktop
gio set ~/Desktop/oakd-demo.desktop metadata::trusted true
```

Then refresh the desktop (right-click → Refresh, or log out/in).

## Useful diagnostic one-liners

```bash
# Is the camera plugged in and enumerated?
lsusb | grep 03e7

# What did the kernel see when I plugged it in?
sudo dmesg | tail -30

# Is the venv set up correctly?
source ~/oakd-env/bin/activate
python -c "import depthai as dai; print(dai.__version__)"

# What presets does my installed DepthAI support?
python -c "import depthai as dai; \
  print([x for x in dir(dai.node.StereoDepth.PresetMode) \
  if not x.startswith('_')])"

# What nodes does my DepthAI version expose?
python -c "import depthai as dai; \
  print([x for x in dir(dai.node) if not x.startswith('_')])"
```
