# RetailVision

**People counting, pedestrian tracking and dwell maps for fixed cameras.**

[**▶ Open the interactive demo**](https://codexyd123.github.io/retailvision/) &nbsp; · &nbsp; [Try the labeling tool](https://codexyd123.github.io/retailvision/label.html) &nbsp; · &nbsp; [See the measurements](results/README.md)

[![Open the 30-second RetailVision demo with tracking, a selectable event log and a heatmap](docs/media/review.png)](https://codexyd123.github.io/retailvision/)

## One person, two crossings

Look for **ID 10**. Select **00:05.31** in the log to see the person enter. Select **00:10.70** to watch them return. Each click starts playback one second before the crossing so you can check the direction yourself. The yellow arrow points in.

The browser replays a completed analysis of an outdoor pedestrian sample. The video's counters follow playback. The figures beside it cover the full 30 seconds. Switch to **Dwell heatmap** to see where tracked people spent time, or [download the event log](https://codexyd123.github.io/retailvision/media/events.csv).

## From a camera feed to an hourly report

The full application processes local recordings and live RTSP streams. Each camera has its own YOLOv8n detector and ByteTrack state. An entrance can count crossings while an aisle or checkout measures activity without contributing to the entrance count.

- **Counting.** Track the center of each box's bottom edge, check that the path intersects the finite line and confirm a change of side beyond a noise margin. Pausing or turning near the line can otherwise create extra counts.
- **Dwell.** Accumulate the observed time at each foot position. A person waiting in one place contributes more than someone walking through it. Colors are relative to the peak in each camera view.
- **Review.** Save time, direction, camera and track ID with each crossing. A local Streamlit dashboard reads SQLite and provides time filters, hourly totals and CSV or JSON exports. IDs are local to a camera session.

[![Screenshot of the Streamlit dashboard with totals, a tracking preview, dwell heatmap, and traffic chart](docs/media/dashboard.png)](docs/media/dashboard.png)

## Measured results

| Check | Observed result | Conditions |
| --- | --- | --- |
| Crossing review | 9 entries, 5 exits, 14 matched | 30-second development clip, same direction within ±0.5 s |
| Concurrent inference and recording | 23.75–23.76 FPS per stream | Three local 1080p RTSP replays, RTX 5070 Ti, H.264 outputs enabled |
| Recovery | Two reconnects on each feed | Forced disconnection every eight seconds of video |

All streams replayed the same public sample. The RTSP load test resized the 768 × 576 clip and repeated frames to deliver 25 FPS. These results describe one workstation and scene. To measure accuracy in a store, use separate clips from that doorway, including crowds, occlusions and turnarounds. [Read the test method and results](results/README.md).

## Inspect the code

This portfolio includes the interactive demo, two standalone Python modules, their tests and recorded measurements. The camera service, model weights and deployment configuration are outside this repository.

| File | What to look for |
| --- | --- |
| [crossing.py](crossing.py) | Directional line geometry, track expiration and interpolated crossing time |
| [evaluate.py](evaluate.py) | One-to-one event matching and count errors across independent clips |
| [tests/](tests/) | Jitter, opposing traffic, occlusions, wrong directions and empty intervals |
| [Reference events](demo_labels.csv) and [predicted events](docs/media/events.csv) | Inputs to the sample evaluation |

Run from the repository root with Python 3.11 or newer. The code samples use the standard library.

```bash
python -m unittest discover -s tests -v
python evaluate.py demo_labels.csv docs/media/events.csv --tolerance 0.5
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [the local demo](http://127.0.0.1:8000/) while the server runs.

## Mark an independent test clip

Open the [labeling tool](https://codexyd123.github.io/retailvision/label.html), choose a local MP4, and click the two endpoints of the gate. Set the arrow to point inside. Pause with Space and mark each entry with **I** and each exit with **O**. Use the arrow keys to move in 0.1-second steps. Save the line and labels before closing the tab. Video stays in your browser.

[![Local labeling tool with an adjustable gate and time-stamped entry and exit marks](docs/media/label.png)](https://codexyd123.github.io/retailvision/label.html)

## Sample attribution

The footage comes from [OpenCV’s vtest.avi](https://github.com/opencv/opencv/blob/4.x/samples/data/vtest.avi). The 30-second excerpt was re-encoded with tracking boxes, trails, IDs and a simulated entrance line. Screenshots and the dwell map use the same sample. [OpenCV license text](OPENCV-LICENSE.txt).
