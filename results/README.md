# RetailVision measurements

[Open the demo](https://codexyd123.github.io/retailvision/) · [Project overview](../README.md) · [RTSP worker reports](measurements.json)

## Entrance counting

The demo uses the first 300 frames of [OpenCV’s vtest.avi](https://github.com/opencv/opencv/blob/4.x/samples/data/vtest.avi), an outdoor scene at 768 × 576 and 10 FPS. A vertical line runs from (553, 144) to (553, 461). Right to left counts as IN. The event CSV uses an illustrative clock and the original elapsed seconds.

| Direction | Labeled | Detected | Matched | Missed | Extra |
| --- | ---: | ---: | ---: | ---: | ---: |
| IN | 9 | 9 | 9 | 0 | 0 |
| OUT | 5 | 5 | 5 | 0 | 0 |

Each label matches at most one prediction, with the same direction within ±0.5 seconds. The line and labels were reviewed on this footage. One initial mark near 8.7 seconds was removed when review showed the person turning before completing a crossing. This is a development check. A store acceptance test needs separate clips labeled before looking at the predictions.

The CPU run took 11.968 s for 300 frames including overlays, H.264 export and output checks. GPU inference took 3.885 s for the same clip. See [CPU results](summary.json), [GPU results](gpu-demo.json), [reference labels](../demo_labels.csv) and [event log](../docs/media/events.csv).

## Simultaneous RTSP replay

A Windows PC with an Intel Core i7-14700KF and NVIDIA RTX 5070 Ti ran Python 3.12.12, PyTorch 2.8.0, Ultralytics 8.3.253 and OpenCV 4.11. Each worker used YOLOv8n at inference size 640 with person filtering and ByteTrack.

FFmpeg stretched the same sample to 1920 × 1080 and repeated frames to reach 25 FPS. A local RTSP server sent the H.264 loop over TCP to three independent workers. All three decoded frames, tracked people, drew trails and updated activity maps. One camera counted crossings.

| Inference and recording | Entrance | Aisle | Checkout |
| --- | ---: | ---: | ---: |
| RTX 5070 Ti, three H.264 exports | 23.76 FPS | 23.75 FPS | 23.76 FPS |
| CPU, recording off | 22.42 FPS | 22.45 FPS | 22.42 FPS |

Each test ran with a 60 s wall-clock limit including worker startup. The rate is the number of frames each worker processed divided by its own processing duration, starting after model loading. It includes stream setup, first inference and finalization. GPU workers ran for about 58.1 s each. Their three video outputs contained 4,140 decoded frames with matching frame-time records. The time limit accounts for the stopped status in the [raw reports](measurements.json).

The reader favors the latest frame and may drop older frames under load. These are average rates. The test did not measure end-to-end latency, native camera bitrates, long-term reliability or three different scenes. The recording settings also differed between the two runs.

## Reconnection test

A separate 33-second CPU run disconnected each 768 × 576, 10 FPS feed after every eight seconds of video. Each worker reconnected twice. The three videos contained 156, 156 and 157 frames. A reconnect clears trajectory history to avoid inferring crossings across an outage.

## Scoring new clips

Use [the browser tool](https://codexyd123.github.io/retailvision/label.html) to save an independent reference CSV with columns `time_s,direction`. For multiple clips create a manifest, one row per clip. Relative paths are resolved against that manifest.

```csv
clip,labels,predictions
quiet,quiet-labels.csv,quiet-events.csv
busy,busy-labels.csv,busy-events.csv
```

```bash
python evaluate.py --manifest clips.csv --tolerance 0.5
```

Matching starts again for each clip. Event F1 is twice the number of matched crossings divided by the total number of labeled and predicted crossings. Count WAPE is the sum of absolute count differences per clip and direction divided by the total number of labels. Empty intervals still contribute false positives. A zero denominator yields null. For hourly count error, split both logs into the same clock hours first.
