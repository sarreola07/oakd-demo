# DepthAI 2 → 3 Migration Notes

DepthAI 3.x is a significant API redesign. Most tutorials and old example
code still target v2, and many examples online silently break against
v3.5+. These are the changes that actually mattered for this demo.

## Pipeline construction

**v2 pattern**

```python
pipeline = dai.Pipeline()
cam = pipeline.create(dai.node.ColorCamera)
cam.setBoardSocket(dai.CameraBoardSocket.RGB)
cam.setResolution(dai.ColorCameraProperties.SensorResolution.THE_1080_P)
cam.setPreviewSize(640, 400)
# ...
xout = pipeline.create(dai.node.XLinkOut)
xout.setStreamName("rgb")
cam.preview.link(xout.input)

with dai.Device(pipeline) as device:
    q = device.getOutputQueue("rgb", 4, False)
```

**v3 pattern**

```python
pipeline = dai.Pipeline()
cam = pipeline.create(dai.node.Camera).build(
    boardSocket=dai.CameraBoardSocket.CAM_A
)
rgb_out = cam.requestOutput(size=(640, 400),
                            type=dai.ImgFrame.Type.BGR888i, fps=30)
q = rgb_out.createOutputQueue(maxSize=4, blocking=False)
pipeline.start()
```

## Specific renames

| v2                                                | v3                                          |
| ------------------------------------------------- | ------------------------------------------- |
| `ColorCamera`                                     | `Camera` (deprecated alias still works)     |
| `MonoCamera`                                      | `Camera` (deprecated alias still works)     |
| `XLinkOut` node                                   | gone — call `.createOutputQueue()` directly |
| `setPreviewSize(w, h)`                            | `requestOutput(size=(w, h), ...)`           |
| `dai.CameraBoardSocket.RGB`                       | `dai.CameraBoardSocket.CAM_A`               |
| `dai.CameraBoardSocket.LEFT`                      | `dai.CameraBoardSocket.CAM_B`               |
| `dai.CameraBoardSocket.RIGHT`                     | `dai.CameraBoardSocket.CAM_C`               |
| `device.getMxId()`                                | `device.getDeviceId()`                      |
| `dai.Device.getAvailableDevices()`                | `dai.Device.getAllAvailableDevices()`       |
| `StereoDepth.PresetMode.HIGH_DENSITY`             | `StereoDepth.PresetMode.DENSITY`            |
| `StereoDepth.PresetMode.HIGH_ACCURACY`            | `StereoDepth.PresetMode.ACCURACY`           |
| Manual mono-cam wiring + `stereo.left.link(...)`  | `StereoDepth.build(autoCreateCameras=True)` |

## Stereo depth — full v3 setup

```python
stereo = pipeline.create(dai.node.StereoDepth).build(
    autoCreateCameras=True,
    presetMode=dai.node.StereoDepth.PresetMode.DENSITY,
    size=(640, 400),
    fps=30,
)
stereo.setOutputSize(640, 400)            # both must be multiples of 16
stereo.setDepthAlign(dai.CameraBoardSocket.CAM_A)
stereo.setLeftRightCheck(True)

q_depth = stereo.depth.createOutputQueue(maxSize=4, blocking=False)
```

`autoCreateCameras=True` creates and links the left/right mono cameras for
you — you don't need to instantiate `MonoCamera` nodes manually.

## How to discover the right names on your install

The fastest way to figure out what your installed version supports is to
ask Python directly:

```bash
# All the public names exposed under depthai.node
python -c "import depthai as dai; \
  print([x for x in dir(dai.node) if not x.startswith('_')])"

# All preset modes for stereo depth
python -c "import depthai as dai; \
  print([x for x in dir(dai.node.StereoDepth.PresetMode) \
  if not x.startswith('_')])"

# Signature of any method
python -c "import depthai as dai; help(dai.node.Camera.build)"
```

This was more reliable than the official docs, which still mostly cover
v2.

## What stays the same

- `dai.Pipeline()` is still the entry point
- `pipeline.create(...)` still creates nodes
- Frame access: `in_msg.getCvFrame()` for RGB, `in_msg.getFrame()` for
  depth
- Depth values are still `uint16` millimetres
- COCO class IDs and YOLO behaviour have nothing to do with DepthAI and
  haven't changed
