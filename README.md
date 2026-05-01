# OAK-D Series 2 — Live Object Detection & Distance Demo

A live demo of the Luxonis OAK-D Series 2 depth camera on Ubuntu 22.04.
Detects people and 79 other COCO objects in real time and overlays the
distance to each one, pulled from the camera's stereo depth.

![demo screenshot — replace with your own](docs/screenshot.png)

## What it does

- Streams RGB from the OAK-D Series 2
- Runs YOLOv8 object detection on every frame (CPU)
- Reads aligned stereo depth at the centre of each detection box
- Draws a coloured box per object with its name, confidence, and distance

Tested on a Dell Precision 5690 running Ubuntu 22.04.5 LTS with DepthAI 3.5.

## Quick start

```bash
git clone https://github.com/<your-username>/oakd-demo.git
cd oakd-demo
chmod +x setup.sh
./setup.sh                 # one-time install
# unplug + replug the camera so the new udev rules apply
source ~/oakd-env/bin/activate
python test_oakd_connection.py   # confirm camera is detected
python oakd_demo.py              # run the demo
```

For a clickable desktop launcher, see [docs/desktop-icon.md](docs/desktop-icon.md).

## Files

| File                        | What it does                                    |
| --------------------------- | ----------------------------------------------- |
| `setup.sh`                  | One-shot installer (system deps, venv, model)   |
| `test_oakd_connection.py`   | Confirms the camera is detected before demo    |
| `oakd_demo.py`              | The actual live demo                            |
| `run.sh`                    | Launcher used by the desktop icon               |
| `docs/`                     | Full setup notes, gotchas, troubleshooting      |

## Controls

Inside the demo window:

- `q` — quit
- `s` — save snapshot to `./snapshots/`
- `p` — pause / resume

## Tuning

Open `oakd_demo.py` and edit the constants near the top:

- `CONFIDENCE_THRESHOLD` — lower (0.30) for more boxes, higher (0.60) for cleaner
- `PREVIEW_W, PREVIEW_H` — output size; both must be multiples of 16
- `FPS` — capture frame rate
- `MODEL` — `yolov8n.pt` is fast; try `yolov8s.pt` for better accuracy
- `DEMO_CLASSES` — set to a list of COCO class IDs to filter the demo;
  leave as `None` to show all 80 classes

## Documentation

- [docs/setup-walkthrough.md](docs/setup-walkthrough.md) — full step-by-step setup
- [docs/desktop-icon.md](docs/desktop-icon.md) — clickable launcher icon
- [docs/troubleshooting.md](docs/troubleshooting.md) — every issue I hit and how I fixed it
- [docs/depthai-v3-notes.md](docs/depthai-v3-notes.md) — DepthAI 2 → 3 API changes that mattered

## Acknowledgements

- The setup approach was loosely inspired by the
  [Articulated Robotics depth-camera video](https://www.youtube.com/watch?v=T9xZ22i9-Ys),
  though the original video walks through ROS integration; this repo uses
  pure Python instead.
- Object detection by [Ultralytics YOLOv8](https://docs.ultralytics.com/).
- Camera SDK by [Luxonis DepthAI](https://docs.luxonis.com/).

## License

MIT — see [LICENSE](LICENSE).
