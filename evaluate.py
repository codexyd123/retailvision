"""Score crossing events for a single clip or a CSV manifest of independent clips."""
import argparse
import csv
import json
from math import isclose, isfinite
from pathlib import Path

DIRECTIONS = ("IN", "OUT")


def load_events(path):
    events = {d: [] for d in DIRECTIONS}
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if not {"time_s", "direction"}.issubset(rows.fieldnames or []):
            raise ValueError(f"{path}: expected columns time_s,direction")
        for i, row in enumerate(rows, 2):
            direction = (row["direction"] or "").strip().upper()
            try:
                seconds = float(row["time_s"] or "nan")
            except ValueError as exc:
                raise ValueError(f"{path}, row {i}: invalid time_s") from exc
            if direction not in events or not isfinite(seconds) or seconds < 0:
                raise ValueError(f"{path}, row {i}: use nonnegative seconds and IN or OUT")
            events[direction].append(seconds)
    return events


def _ratio(numerator, denominator):
    return round(numerator / denominator, 5) if denominator else None


def _scores(manual, detected, matched):
    return dict(precision=_ratio(matched, detected), recall=_ratio(matched, manual),
                event_f1=_ratio(2 * matched, manual + detected))


def compare(labels, predictions, tolerance=0.5):
    if not isfinite(tolerance) or tolerance < 0:
        raise ValueError("Tolerance must be finite and nonnegative.")
    summary = {"tolerance_s": tolerance}
    for direction in DIRECTIONS:
        truth = sorted(labels[direction])
        predicted = sorted(predictions[direction])
        missed, extra = [], []
        i = j = hits = 0
        while i < len(truth) and j < len(predicted):
            # Match the earliest feasible pair. Each event can contribute at most once.
            delta = predicted[j] - truth[i]
            # Account for decimal times such as 1.1 - 1.0 at a tolerance of 0.1.
            if abs(delta) <= tolerance or isclose(abs(delta), tolerance):
                hits += 1
                i += 1
                j += 1
            elif delta < 0:
                extra.append(predicted[j])
                j += 1
            else:
                missed.append(truth[i])
                i += 1
        missed.extend(truth[i:])
        extra.extend(predicted[j:])
        summary[direction] = dict(manual=len(truth), detected=len(predicted),
                                  matched=hits, missed_s=missed, extra_s=extra)
    summary.update(_scores(**_totals([summary[d] for d in DIRECTIONS])))
    return summary


def _totals(rows):
    return {key: sum(row[key] for row in rows) for key in ("manual", "detected", "matched")}


def _aggregate(rows):
    """Pool matched events, but take count differences within each clip and direction."""
    totals = _totals(rows)
    manual, detected, matched = totals["manual"], totals["detected"], totals["matched"]
    error = sum(abs(row["manual"] - row["detected"]) for row in rows)
    return dict(**totals, **_scores(**totals), missed=manual - matched, extra=detected - matched,
                sum_abs_count_error=error, count_wape=_ratio(error, manual))


def evaluate_manifest(path, tolerance=0.5):
    """Resolve event files relative to the manifest. Event times restart in each clip."""
    path = Path(path)
    clips = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        columns = ("clip", "labels", "predictions")
        if not set(columns).issubset(rows.fieldnames or []):
            raise ValueError(f"{path}: expected columns clip,labels,predictions")
        for i, row in enumerate(rows, 2):
            clip, labels, predictions = ((row[key] or "").strip() for key in columns)
            if not (clip and labels and predictions) or None in row:
                raise ValueError(f"{path}, row {i}: check clip, labels and predictions fields")
            if clip in clips:
                raise ValueError(f"{path}, row {i}: duplicate clip {clip!r}")
            clips[clip] = compare(load_events(path.parent / labels),
                                  load_events(path.parent / predictions), tolerance)
    if not clips:
        raise ValueError(f"{path}: no clips in manifest")
    by_direction = {d: _aggregate([clip[d] for clip in clips.values()]) for d in DIRECTIONS}
    overall = _aggregate([clip[d] for clip in clips.values() for d in DIRECTIONS])
    return dict(tolerance_s=tolerance, overall=overall, by_direction=by_direction, clips=clips)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("labels", nargs="?", help="Manual event CSV for one clip")
    parser.add_argument("predictions", nargs="?", help="Predicted event CSV for the same clip")
    parser.add_argument("--manifest", help="CSV with clip,labels,predictions columns")
    parser.add_argument("--tolerance", type=float, default=0.5,
                        help="Maximum time difference in seconds (default 0.5)")
    args = parser.parse_args()
    try:
        if args.manifest is not None:
            if args.labels or args.predictions:
                parser.error("Use either --manifest or two event files.")
            report = evaluate_manifest(args.manifest, args.tolerance)
        elif args.labels and args.predictions:
            report = compare(load_events(args.labels), load_events(args.predictions), args.tolerance)
        else:
            parser.error("Provide labels and predictions, or --manifest.")
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
