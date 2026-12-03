"""Use --example OUTPUT to create a synthetic, reusable Engine-format evidence sample."""
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

from PIL import Image

CLI = Path(__file__).resolve().parents[1] / "scripts" / "visual_calibration.py"


def make_run(root, name, changed, profile="a"):
    folder = root / name
    folder.mkdir(parents=True)
    index = []

    def put(filename, data, kind):
        (folder / filename).write_bytes(data)
        index.append({"path": filename, "type": kind, "sha256": hashlib.sha256(data).hexdigest(),
                      "size": len(data), "contentType": "image/png" if kind == "screenshot" else "application/json"})

    refs = []
    for role in ("baseline", "actual", "diff"):
        img = Image.new("RGBA", (10, 10), "white")
        if role != "baseline":
            for i in changed:
                img.putpixel((i % 10, i // 10), (255, 0, 0, 255) if role == "diff" else (0, 0, 0, 255))
        output = io.BytesIO()
        img.save(output, format="PNG")
        filename = f"check-{len(index)}.png"
        put(filename, output.getvalue(), "screenshot")
        refs.append({"role": role, "path": filename})
    ratio = len(changed) / 100
    passed = ratio <= 0.01
    verdict = "passed" if passed else "failed"
    report = {"schemaVersion": "qa.checkReport/v1", "nodeId": "hero", "kind": "image",
              "verdict": verdict, "reason": "MATCH" if passed else "IMAGE_DIFFERENCE",
              "profileHash": "sha256:" + profile * 64, "referenceHash": "sha256:" + "b" * 64, "artifactRefs": refs,
              "actual": {"changedPixels": len(changed), "comparedPixels": 100, "diffRatio": ratio},
              "expected": {"maxDiffRatio": 0.01}, "tolerance": {"maxDiffRatio": 0.01, "channelTolerance": 0}}
    put("check-3.json", json.dumps(report).encode(), "check-report")
    run = {"schemaVersion": "qa.result/v1", "runId": name, "attempt": 1, "status": "finished",
           "startedAt": "2026-12-01T00:00:00Z", "finishedAt": "2026-12-01T00:00:01Z",
           "outcome": verdict, "artifacts": index, "cleanupErrors": [], "visitedNodes": ["hero"],
           "unvisitedNodes": [], "executed": {"platform": "web", "engineVersion": "0.1.0-alpha.10",
           "flowSnapshotHash": "sha256:" + "c" * 64, "blueprintSnapshotHash": "sha256:" + "d" * 64}}
    if not passed:
        run["failure"] = {"nodeId": "hero", "code": "ASSERTION_FAILED", "message": "Check IMAGE_DIFFERENCE",
                          "phase": "step"}
    (folder / "result.json").write_text(json.dumps(run), encoding="utf-8")
    return folder


def example(root):
    return (make_run(root, "repeat-1", []), make_run(root, "repeat-2", [0]),
            make_run(root, "mutation", [0, 1, 2, 3]))


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.r1, self.r2, self.mut = example(self.root)

    def call(self, normal=None, changed=None, ratio=None, validation_normal=None, validation_changed=None):
        args = [sys.executable, "-B", str(CLI), "--node", "hero", "--unchanged",
                *(normal or [self.r1, self.r2]), "--changed", *(changed or [self.mut])]
        if ratio is not None:
            args.extend(["--max-diff-ratio", str(ratio)])
        if validation_normal is not None:
            args.extend(["--validation-unchanged", *validation_normal])
        if validation_changed is not None:
            args.extend(["--validation-changed", *validation_changed])
        process = subprocess.run(args, text=True, capture_output=True, check=False, timeout=15)
        return process.returncode, json.loads(process.stderr if process.returncode == 2 else process.stdout)

    def test_samples_separate_and_noise_is_located(self):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        status, report = self.call()
        self.assertEqual(status, 0)
        self.assertEqual(report["repeatNoise"], {"unionPixels": 1, "boundsXYXYExclusive": [0, 0, 1, 1]})
        self.assertEqual(report["observedRange"], {"minInclusive": .01, "maxExclusive": .04})
        self.assertEqual(report["missedMutations"], 0)
        self.assertNotIn("validation", report)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_upper_boundary_misses_known_mutation(self):
        status, report = self.call(ratio=.04)
        self.assertEqual((status, report["missedMutations"]), (1, 1))

    def test_zero_causes_false_alarm(self):
        status, report = self.call(ratio=0)
        self.assertEqual((status, report["falseAlarms"]), (1, 1))

    def test_overlap_has_no_feasible_threshold(self):
        zero_change = make_run(self.root, "indistinguishable", [])
        status, report = self.call(changed=[zero_change])
        self.assertEqual(status, 1)
        self.assertIsNone(report["observedRange"])

    def test_profile_mismatch(self):
        different = make_run(self.root, "other-profile", [1], profile="e")
        self.assertEqual(self.call(changed=[different])[0], 2)

    def test_sample_shortage_and_reused_run(self):
        self.assertEqual(self.call(normal=[self.r1])[0], 2)
        self.assertEqual(self.call(normal=[self.r1, self.r1])[0], 2)

    def test_tampered_evidence(self):
        path = self.r2 / "check-2.png"
        path.write_bytes(path.read_bytes() + b"x")
        self.assertEqual(self.call()[0], 2)

    def test_undecodable_capture_is_not_accepted_as_visual_evidence(self):
        path = self.mut / "check-1.png"
        original = path.read_bytes()
        offset = original.index(b"IDAT") - 4
        end = offset + 12 + int.from_bytes(original[offset:offset+4], "big")
        empty_data = zlib.compress(b"")
        chunk = b"IDAT" + empty_data
        incomplete = (original[:offset] + len(empty_data).to_bytes(4, "big") + chunk
                      + zlib.crc32(chunk).to_bytes(4, "big") + original[end:])
        path.write_bytes(incomplete)
        result = self.mut / "result.json"
        run = json.loads(result.read_bytes())
        entry = next(item for item in run["artifacts"] if item["path"] == path.name)
        entry.update(size=len(incomplete), sha256=hashlib.sha256(incomplete).hexdigest())
        result.write_text(json.dumps(run), encoding="utf-8")
        self.assertEqual(self.call()[0], 2)

    def test_blocked_session_and_nan(self):
        self.assertEqual(self.call(ratio="nan")[0], 2)
        result = self.r1 / "result.json"
        data = json.loads(result.read_bytes())
        data["outcome"] = "blocked"
        result.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self.call()[0], 2)

    def test_validation_reports_false_alarm_and_miss_without_retuning(self):
        normal = make_run(self.root, "new-normal", [26, 27])
        mutation = make_run(self.root, "subtle-change", [99])
        status, report = self.call(validation_normal=[normal], validation_changed=[mutation])
        self.assertEqual(status, 1)
        self.assertEqual(report["observedRange"], {"minInclusive": .01, "maxExclusive": .04})
        self.assertEqual(report["repeatNoise"]["unionPixels"], 1)
        self.assertEqual((report["falseAlarms"], report["missedMutations"]), (0, 0))
        validation = report["validation"]
        self.assertEqual((validation["status"], validation["falseAlarms"], validation["missedMutations"]),
                         ("review", 1, 1))
        self.assertEqual(validation["samples"]["changed"][0]["testedVerdict"], "passed")

    def test_explicit_threshold_is_shared_by_both_sets(self):
        normal = make_run(self.root, "other-normal", [0, 1])
        mutation = make_run(self.root, "other-change", [0, 1, 2])
        status, report = self.call(ratio=.02, validation_normal=[normal], validation_changed=[mutation])
        self.assertEqual(status, 0)
        self.assertEqual(report["validation"]["status"], "separates_samples")
        row = report["validation"]["samples"]["unchanged"][0]
        self.assertEqual((row["engineVerdict"], row["testedVerdict"]), ("failed", "passed"))

    def test_validation_requires_both_groups_and_separate_runs(self):
        fresh = make_run(self.root, "independent", [])
        self.assertEqual(self.call(validation_normal=[fresh])[0], 2)
        self.assertEqual(self.call(validation_normal=[fresh], validation_changed=[self.mut])[0], 2)
        self.assertEqual(self.call(validation_normal=[fresh], validation_changed=[fresh])[0], 2)

    def test_validation_checks_context_and_shared_budget(self):
        normal = make_run(self.root, "new-normal", [])
        mutation = make_run(self.root, "different-profile", [2, 3], profile="e")
        self.assertEqual(self.call(validation_normal=[normal], validation_changed=[mutation])[0], 2)
        status, error = self.call(validation_normal=[normal]*29, validation_changed=[mutation])
        self.assertEqual(status, 2)
        self.assertIn("32", error["reason"])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--example":
        destination = Path(sys.argv[2])
        example(destination)
        make_run(destination, "validation-normal", [0, 1])
        make_run(destination, "validation-mutation", [99])
    else:
        unittest.main()
