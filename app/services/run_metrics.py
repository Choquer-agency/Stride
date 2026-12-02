"""Shared run metrics projection for sync, API, MCP and webhooks.

Observed boundaries come from the app, never from guessed planned distances.
"""
import copy
import json
import math


def parse_list(raw):
    if isinstance(raw, list):
        return raw
    try:
        value = json.loads(raw) if raw else []
        return value if isinstance(value, list) else []
    except (ValueError, TypeError):
        return []


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _elapsed(raw):
    try:
        return sum(float(part) * 60 ** index for index, part in enumerate(reversed(raw.split(":"))))
    except (ValueError, AttributeError):
        return None


def _average(samples, start, end, keys, expiry=10):
    points = sorted((sample for sample in samples if isinstance(sample, dict)
                     and number(sample.get("t"))), key=lambda sample: sample["t"])
    total = coverage = 0
    for index, sample in enumerate(points):
        value = next((sample[key] for key in keys if number(sample.get(key))), None)
        if value is None:
            continue
        next_time = points[index + 1]["t"] if index + 1 < len(points) else end
        weight = max(0, min(end, next_time, sample["t"] + expiry) - max(start, sample["t"]))
        total += value * weight
        coverage += weight
    return total / coverage if coverage else None


def nonempty_metrics(value):
    """Treat absent optional streams as omissions on older-client retries."""
    if not isinstance(value, dict):
        return {}
    result = {}
    for key, item in value.items():
        if isinstance(item, dict):
            item = nonempty_metrics(item)
        if item is not None and item != [] and item != {}:
            result[key] = item
    return result


def normalize_metrics(metrics=None, hr=None, splits=None, distance_km=None, duration_s=None, infer_laps=True):
    """Keep unknown/provider fields intact and enrich only recorded data."""
    result = copy.deepcopy(metrics) if isinstance(metrics, dict) else {}
    if not result.get("hr_samples") and parse_list(hr):
        result["hr_samples"] = parse_list(hr)
    if not result.get("splits") and parse_list(splits):
        result["splits"] = parse_list(splits)
    segments = result.get("segments")
    if not segments and infer_laps:
        # Old/free runs have actual km splits, but no observed planned-step boundaries.
        segments = []
        start = 0
        distance = 0
        for index, split in enumerate(result.get("splits") or []):
            if not isinstance(split, dict):
                continue
            end = _elapsed(split.get("time"))
            kilometer = split.get("kilometer")
            if end is None or not number(kilometer) or end <= start:
                continue
            segments.append({"step_index": index, "type": "lap", "planned": {},
                             "status": "completed", "start_time_s": start, "end_time_s": end,
                             "start_distance_m": distance, "end_distance_m": kilometer * 1000})
            start, distance = end, kilometer * 1000
        if (number(distance_km) and number(duration_s) and duration_s > start
                and distance_km * 1000 > distance):
            segments.append({"step_index": len(segments), "type": "lap", "planned": {},
                             "status": "partial", "start_time_s": start, "end_time_s": duration_s,
                             "start_distance_m": distance, "end_distance_m": distance_km * 1000})
    treadmill = result.get("treadmill") or {}
    incline = treadmill.get("reported_incline_samples") or treadmill.get("incline_samples") or []
    hr_samples = result.get("hr_samples") or []
    enriched = []
    for segment in segments or []:
        if not isinstance(segment, dict):
            continue
        segment = copy.deepcopy(segment)
        start, end = segment.get("start_time_s"), segment.get("end_time_s")
        d0, d1 = segment.get("start_distance_m"), segment.get("end_distance_m")
        if all(number(value) for value in (start, end, d0, d1)) and end > start and d1 >= d0:
            duration, distance = end - start, d1 - d0
            pace = duration * 1000 / distance if distance > 0 else None
            heart_rates = [point.get("bpm", point.get("value")) for point in hr_samples
                           if isinstance(point, dict) and number(point.get("t"))
                           and start <= point["t"] < end
                           and number(point.get("bpm", point.get("value")))]
            actual = {"duration_s": duration, "distance_m": distance,
                      "avg_pace_sec_per_km": pace, "avg_speed_kmh": distance / duration * 3.6,
                      "avg_heart_rate": _average(hr_samples, start, end, ("bpm", "value")),
                      "max_heart_rate": max(heart_rates) if heart_rates else None,
                      "avg_incline_percent": _average(incline, start, end, ("percent", "value"))}
            planned = segment.get("planned") or {}
            delta = {}
            for field in ("duration_s", "distance_m"):
                if number(planned.get(field)):
                    delta[field] = actual[field] - planned[field]
            low, high = planned.get("pace_min_sec_per_km"), planned.get("pace_max_sec_per_km")
            if pace is not None and number(low) and number(high):
                delta["pace_sec_per_km"] = pace - min(max(pace, low), high)
            segment.update(actual=actual, deviation=delta)
        enriched.append(segment)
    if enriched:
        result["segments"] = enriched
    return result


def step_summary(metrics):
    return [{key: segment.get(key) for key in ("step_index", "type", "status", "planned", "actual", "deviation")}
            for segment in metrics.get("segments", []) if isinstance(segment, dict)]


def select_streams(metrics, limit=200, full_fidelity=False, streams=None):
    """Sample arrays independently; segments and their summaries are never sampled.

    A stream name is a top-level key or treadmill.<field>. Selecting treadmill
    includes all its streams. Unknown metadata remains available.
    """
    result = copy.deepcopy(metrics)
    counts = {}

    def visit(parent, prefix=""):
        for key in list(parent):
            value = parent[key]
            name = prefix + key
            if isinstance(value, dict):
                visit(value, name + ".")
            elif isinstance(value, list) and key not in {"segments", "splits"}:
                if streams is not None and name not in streams and name.split(".")[0] not in streams:
                    del parent[key]
                    continue
                counts[name] = len(value)
                if not full_fidelity and len(value) > limit:
                    parent[key] = [value[round(i * (len(value) - 1) / (limit - 1))] for i in range(limit)]
    visit(result)
    return result, counts
