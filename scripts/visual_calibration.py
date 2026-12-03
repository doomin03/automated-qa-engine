"""Calibrate a web image check from unchanged and deliberately changed Engine runs."""
import argparse
import hashlib
import io
import json
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops


def require(condition, message):
    if not condition:
        raise ValueError(message)


def bounded_file(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, f"file exceeds size budget: {path.name}")
    return data


def valid_hash(value):
    return isinstance(value, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", value) is not None


def artifact(root, index, name, kind):
    require(isinstance(name, str) and re.fullmatch(r"[a-zA-Z0-9_-]+\.[a-z]+", name),
            "invalid artifact filename")
    path = (root / name).resolve(strict=True)
    require(path.parent == root, "artifact outside run")
    meta = index[name]
    require(meta["type"] == kind, "incorrect artifact type")
    limit = 1024 * 1024 if kind == "check-report" else 10 * 1024 * 1024
    data = bounded_file(path, limit)
    require(len(data) == meta["size"] and hashlib.sha256(data).hexdigest() == meta["sha256"],
            f"artifact hash or length mismatch: {name}")
    return data


def read_png(data, mask=False):
    with Image.open(io.BytesIO(data), formats=["PNG"]) as image:
        require(image.width * image.height <= 16_777_216 and image.n_frames == 1,
                "image exceeds format or pixel budget")
        image.verify()
    # PNG chunk integrity does not guarantee a complete, decodable pixel stream.
    with Image.open(io.BytesIO(data), formats=["PNG"]) as image:
        if not mask:
            image.load()
            return image.size
        rgba = image.convert("RGBA")
        colors = rgba.getcolors(2)
        require(colors and all(color in ((255, 0, 0, 255), (255, 255, 255, 255))
                               for _, color in colors), "unknown Engine diff encoding")
        return ImageChops.invert(rgba.getchannel("G"))


def fraction(value):
    return type(value) in (float, int) and math.isfinite(value) and 0 <= value <= 1


def sample(folder, node):
    root = folder.resolve(strict=True)
    run = json.loads(bounded_file(root / "result.json", 1024 * 1024))
    require(run["schemaVersion"] == "qa.result/v1" and run["status"] == "finished"
            and run["outcome"] in ("passed", "failed") and not run["cleanupErrors"],
            "run must have a finished passed/failed result with clean teardown")
    require(run["executed"]["platform"] == "web" and isinstance(run["runId"], str)
            and run["runId"].strip(), "web run ID required")
    entries = run["artifacts"]
    require(len(entries) <= 256, "too many artifacts")
    index = {entry["path"]: entry for entry in entries}
    require(len(index) == len(entries), "duplicate artifact filename")
    selected = []
    for entry in entries:
        if entry["type"] == "check-report":
            report = json.loads(artifact(root, index, entry["path"], "check-report"))
            if report["nodeId"] == node and report["kind"] == "image":
                selected.append(report)
    require(len(selected) == 1, "one image report required for selected node")
    report = selected[0]
    require(report["schemaVersion"] == "qa.checkReport/v1" and
            (report["verdict"], report["reason"]) in (("passed", "MATCH"), ("failed", "IMAGE_DIFFERENCE")),
            "image check was not comparable")
    if run["outcome"] == "failed":
        require(run["failure"].get("nodeId") == node and report["verdict"] == "failed",
                "unrelated run failure")
    else:
        require(report["verdict"] == "passed", "run and image verdict disagree")
    require(valid_hash(report["profileHash"]) and valid_hash(report["referenceHash"]),
            "verified profile and reference hashes required")
    images = {ref["role"]: ref["path"] for ref in report["artifactRefs"]}
    require(len(report["artifactRefs"]) == 3 and images.keys() == {"baseline", "actual", "diff"}
            and len(set(images.values())) == 3, "three distinct image roles required")
    sizes = [read_png(artifact(root, index, images[role], "screenshot")) for role in ("baseline", "actual")]
    diff = read_png(artifact(root, index, images["diff"], "screenshot"), mask=True)
    require(sizes[0] == sizes[1] == diff.size, "PNG dimensions differ")
    pixels = diff.width * diff.height
    changed = diff.histogram()[255]
    ratio = changed / pixels
    actual = report["actual"]
    tolerance = report["tolerance"]
    channel = tolerance["channelTolerance"]
    limit = tolerance["maxDiffRatio"]
    require(type(channel) is int and 0 <= channel <= 255 and fraction(limit),
            "invalid Engine tolerance")
    require(actual["comparedPixels"] == pixels and actual["changedPixels"] == changed
            and actual["diffRatio"] == ratio and report["expected"]["maxDiffRatio"] == limit
            and (ratio <= limit) == (report["verdict"] == "passed"), "diff, counts or verdict disagree")
    identity = {"version": run["executed"]["engineVersion"], "profileHash": report["profileHash"],
                "referenceHash": report["referenceHash"], "baselineSha256": index[images["baseline"]]["sha256"],
                "size": sizes[0], "channelTolerance": channel, "maxDiffRatio": limit}
    return identity, {"runId": run["runId"], "engineVerdict": report["verdict"], "diffRatio": ratio,
                      "changedPixels": changed}, diff


def read_groups(node, unchanged, changed, seen, identity=None, measure_noise=False):
    union = None
    groups = {"unchanged": [], "changed": []}
    for group, folders in (("unchanged", unchanged), ("changed", changed)):
        for folder in folders:
            context, row, diff = sample(folder, node)
            if identity is None:
                identity = context
            require(context == identity, "engine, profile, reference, baseline, dimensions or tolerance differ")
            require(row["runId"] not in seen, "duplicate run ID")
            seen.add(row["runId"])
            groups[group].append(row)
            if measure_noise and group == "unchanged":
                union = diff if union is None else ImageChops.lighter(union, diff)
    return identity, groups, union


def evaluate(groups, threshold):
    false_alarms = sum(row["diffRatio"] > threshold for row in groups["unchanged"])
    missed = sum(row["diffRatio"] <= threshold for row in groups["changed"])
    return {"status": "review" if false_alarms or missed else "separates_samples",
            "falseAlarms": false_alarms, "missedMutations": missed}


def calibrate(node, unchanged, changed, proposed=None, validation_unchanged=None, validation_changed=None):
    require(len(unchanged) >= 2 and len(changed) >= 1, "need at least 2 unchanged and 1 changed calibration run")
    validate = validation_unchanged is not None or validation_changed is not None
    if validate:
        require(validation_unchanged and validation_changed, "both unchanged and changed validation runs are required")
    count = len(unchanged) + len(changed) + len(validation_unchanged or []) + len(validation_changed or [])
    require(count <= 32, "at most 32 total runs")
    require(proposed is None or fraction(proposed), "proposed ratio must be in [0, 1]")
    seen = set()
    identity, groups, union = read_groups(node, unchanged, changed, seen, measure_noise=True)
    threshold = identity["maxDiffRatio"] if proposed is None else proposed
    nominal = [r["diffRatio"] for r in groups["unchanged"]]
    controls = [r["diffRatio"] for r in groups["changed"]]
    lower, upper = max(nominal), min(controls)
    report = {"schemaVersion": "qa.visualCalibration/v1", "nodeId": node, "context": identity,
              **evaluate(groups, threshold), "testedMaxDiffRatio": threshold,
              "observedRange": {"minInclusive": lower, "maxExclusive": upper} if lower < upper else None,
              "repeatNoise": {"unionPixels": union.histogram()[255], "boundsXYXYExclusive": union.getbbox()},
              "samples": groups}
    if validate:
        _, holdout, _ = read_groups(node, validation_unchanged, validation_changed, seen, identity)
        for rows in holdout.values():
            for row in rows:
                row["testedVerdict"] = "passed" if row["diffRatio"] <= threshold else "failed"
        report["validation"] = {**evaluate(holdout, threshold), "samples": holdout}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", required=True)
    parser.add_argument("--unchanged", nargs="+", required=True, type=Path)
    parser.add_argument("--changed", nargs="+", required=True, type=Path)
    parser.add_argument("--max-diff-ratio", type=float)
    parser.add_argument("--validation-unchanged", nargs="+", type=Path, help="independent unchanged runs")
    parser.add_argument("--validation-changed", nargs="+", type=Path, help="independent mutation runs")
    args = parser.parse_args()
    try:
        report = calibrate(args.node, args.unchanged, args.changed, args.max_diff_ratio,
                           args.validation_unchanged, args.validation_changed)
    except (OSError, KeyError, ValueError, TypeError, AttributeError, OverflowError,
            RecursionError, SyntaxError, Image.DecompressionBombError) as exc:
        print(json.dumps({"status": "invalid_input", "reason": str(exc)}, ensure_ascii=True), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(report["status"] == "review" or report.get("validation", {}).get("status") == "review")


if __name__ == "__main__":
    sys.exit(main())
