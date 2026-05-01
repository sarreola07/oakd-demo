#!/usr/bin/env python3
"""
OAK-D Series 2 — Live Object Detection Demo (DepthAI 3.x)

- RGB feed from OAK-D
- YOLOv8 detection across all 80 COCO classes
- Per-object distance from the stereo depth stream, aligned to RGB
- Color-coded boxes by class, FPS + count HUD
- Keys:  q quit   s save snapshot   p pause/resume

Run inside the venv:
    source ~/oakd-env/bin/activate
    python oakd_demo.py
"""

import sys
import time
from pathlib import Path

import cv2
import numpy as np
import depthai as dai
from ultralytics import YOLO

# -----------------------------------------------------------------------------
# Tunables — change these and rerun.
# -----------------------------------------------------------------------------
CONFIDENCE_THRESHOLD = 0.45     # 0.3 = more boxes, more false positives
PREVIEW_W, PREVIEW_H = 640, 400 # output size for both RGB and depth
FPS = 30
MODEL = "yolov8n.pt"            # n=nano (fastest), s=small, m=medium

# Restrict to a useful demo subset? Set to None to show ALL 80 COCO classes.
# COCO IDs that demo well: 0 person, 24 backpack, 26 handbag, 39 bottle,
# 41 cup, 56 chair, 62 tv, 63 laptop, 64 mouse, 66 keyboard, 67 cell phone,
# 73 book.
DEMO_CLASSES = None  # e.g. {0, 39, 56, 62, 63, 66, 67, 73}


def color_for_class(class_id: int):
    """Stable, distinct color per class via HSV cycling."""
    hue = (class_id * 31) % 180
    hsv = np.uint8([[[hue, 200, 255]]])
    bgr = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)[0, 0]
    return int(bgr[0]), int(bgr[1]), int(bgr[2])


def median_distance_mm(depth_frame, cx, cy, half=4):
    """Median depth in a small window — robust to a few invalid pixels."""
    h, w = depth_frame.shape
    if not (0 <= cx < w and 0 <= cy < h):
        return 0
    x0, x1 = max(0, cx - half), min(w, cx + half + 1)
    y0, y1 = max(0, cy - half), min(h, cy + half + 1)
    region = depth_frame[y0:y1, x0:x1]
    valid = region[(region > 0) & (region < 10000)]  # 0..10m sanity window
    if valid.size == 0:
        return 0
    return int(np.median(valid))


def format_distance(mm: int) -> str:
    if mm <= 0:
        return "?"
    if mm < 1000:
        return f"{mm/10:.1f}cm"
    return f"{mm/1000:.2f}m"


def draw_box(frame, x1, y1, x2, y2, color, label):
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
    cv2.rectangle(frame, (x1, y1 - th - 8), (x1 + tw + 6, y1), color, -1)
    cv2.putText(frame, label, (x1 + 3, y1 - 4),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)


def draw_hud(frame, fps, n_detections, paused):
    lines = [
        f"FPS: {fps:5.1f}",
        f"Detections: {n_detections}",
        "q quit   s save   p pause",
    ]
    if paused:
        lines.append("PAUSED")
    for i, txt in enumerate(lines):
        y = 22 + i * 22
        (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
        cv2.rectangle(frame, (8, y - th - 4), (12 + tw, y + 4), (0, 0, 0), -1)
        cv2.putText(frame, txt, (10, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 1, cv2.LINE_AA)


def main():
    print(f"Loading {MODEL}...")
    model = YOLO(MODEL)
    names = model.names  # {id: "person", ...}
    print("Model loaded.\n")

    snapshots_dir = Path("snapshots")
    snapshots_dir.mkdir(exist_ok=True)

    # -------------------------------------------------------------------------
    # DepthAI 3.x pipeline.
    #
    # The v3 pattern is much shorter than v2:
    #   1. Create a Pipeline.
    #   2. Build the RGB Camera, ask for an output of a specific size.
    #   3. Build a StereoDepth node with autoCreateCameras=True; it creates
    #      and wires the left/right mono cams for us.
    #   4. Align depth to RGB.
    #   5. Call createOutputQueue() on each output we want host-side.
    #   6. start() the pipeline and read from the queues.
    # -------------------------------------------------------------------------
    pipeline = dai.Pipeline()

    # RGB
    cam_rgb = pipeline.create(dai.node.Camera).build(
        boardSocket=dai.CameraBoardSocket.CAM_A
    )
    rgb_out = cam_rgb.requestOutput(
        size=(PREVIEW_W, PREVIEW_H),
        type=dai.ImgFrame.Type.BGR888i,
        fps=FPS,
    )

    # Stereo depth — autoCreateCameras handles left/right mono setup
    stereo = pipeline.create(dai.node.StereoDepth).build(
        autoCreateCameras=True,
        presetMode=dai.node.StereoDepth.PresetMode.DENSITY,
        size=(PREVIEW_W, PREVIEW_H),
        fps=FPS,
    )
    # Align depth to the RGB camera so detection coords map 1:1 to depth pixels
    stereo.setOutputSize(PREVIEW_W, PREVIEW_H)
    stereo.setDepthAlign(dai.CameraBoardSocket.CAM_A)
    stereo.setLeftRightCheck(True)

    # Host-side queues
    q_rgb = rgb_out.createOutputQueue(maxSize=4, blocking=False)
    q_dep = stereo.depth.createOutputQueue(maxSize=4, blocking=False)

    # -------------------------------------------------------------------------
    # Run loop
    # -------------------------------------------------------------------------
    paused = False
    last_frame = None
    t_prev = time.time()
    fps_smoothed = 0.0
    snap_count = 0

    print("Connecting to OAK-D... (a window will open once frames arrive)")
    pipeline.start()
    try:
        while pipeline.isRunning():
            if not paused:
                in_rgb = q_rgb.tryGet()
                in_dep = q_dep.tryGet()
                if in_rgb is None or in_dep is None:
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        break
                    continue

                frame = in_rgb.getCvFrame()
                depth = in_dep.getFrame()  # uint16, millimeters

                # If sizes drift (shouldn't, but cheap insurance), align them
                if depth.shape[:2] != frame.shape[:2]:
                    depth = cv2.resize(depth, (frame.shape[1], frame.shape[0]),
                                       interpolation=cv2.INTER_NEAREST)

                # YOLO inference
                results = model(frame, conf=CONFIDENCE_THRESHOLD, verbose=False)

                n_drawn = 0
                for r in results:
                    if r.boxes is None:
                        continue
                    for box in r.boxes:
                        cls_id = int(box.cls[0])
                        if DEMO_CLASSES is not None and cls_id not in DEMO_CLASSES:
                            continue
                        conf = float(box.conf[0])
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

                        dist_mm = median_distance_mm(depth, cx, cy)
                        color = color_for_class(cls_id)
                        label = f"{names[cls_id]} {conf:.2f} | {format_distance(dist_mm)}"

                        draw_box(frame, x1, y1, x2, y2, color, label)
                        cv2.drawMarker(frame, (cx, cy), color,
                                       cv2.MARKER_CROSS, 12, 2)
                        n_drawn += 1

                # Smoothed FPS
                t_now = time.time()
                inst = 1.0 / max(t_now - t_prev, 1e-6)
                t_prev = t_now
                fps_smoothed = (
                    0.9 * fps_smoothed + 0.1 * inst if fps_smoothed else inst
                )

                draw_hud(frame, fps_smoothed, n_drawn, paused)
                last_frame = frame

            if last_frame is not None:
                cv2.imshow("OAK-D Demo", last_frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('p'):
                paused = not paused
                print("Paused" if paused else "Resumed")
            elif key == ord('s') and last_frame is not None:
                snap_count += 1
                path = snapshots_dir / f"snap_{int(time.time())}_{snap_count:03d}.png"
                cv2.imwrite(str(path), last_frame)
                print(f"Saved {path}")
    finally:
        pipeline.stop()
        cv2.destroyAllWindows()
        print("Done.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted.")
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback; traceback.print_exc()
        sys.exit(1)
