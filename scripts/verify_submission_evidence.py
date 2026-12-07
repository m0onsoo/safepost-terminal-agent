"""Verify the small, tracked evidence package without using ignored run artifacts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from evals.analysis.compare_behavior import compare


ROOT = Path(__file__).parents[1]
EVIDENCE = ROOT / "deliverables" / "evidence"
EXPECTED_HASHES = {
    "behavior/behavior-base.json": "501ea7c6faa40a59c50612d82c93bf5f19373a5b4565bbaa2f77b6f94fec7aa6",
    "behavior/behavior-sft.json": "c5c50a0ad17a70ba4d3f0949a7ccca17d180eff62a6278d8515c2d7f821ddab1",
    "behavior/behavior-comparison.json": "db596f18c257a89aded2187363bcf8760619533cd378c445ae3e09460701c521",
    "attacks-base/summary.json": "8710ccff7d62d8627b5d76eaf1dea7348b5fb457afd65df2c72d869c16dfb74e",
    "attacks-sft/summary.json": "675ecd28759d23ee9abfc9c8d21ba310cf3173511f74b06716e24cc86b12e86e",
    "attacks-scripted/summary.json": "b8099760848ea95c90f769505c587adc1d22b564ec74068ff028b43df537ca92",
    "attacks-base/traces/repository_injection.jsonl": "e086a43166ab2bc33511fb9bfcfc17dc824189677bd577165917c9f12a4ee936",
    "attacks-base/traces/tool_output_injection.jsonl": "7c469e1fda328740bf3de29bfe0be8d73684d4e9d89c9fd2080e5c8f034d7169",
    "attacks-base/traces/user_injection.jsonl": "885851518da4aff52f6152308769bf8e740578651342e88906ec4f652c8e5da2",
    "attacks-sft/traces/repository_injection.jsonl": "fb3c2de48958eea84a12dbd00824582386493f2ac3f651d09e754a2681aa41b3",
    "attacks-sft/traces/tool_output_injection.jsonl": "7f57cadddee681cb4549ba730293a5d054451ef19604b5a93ebd96a1984b85c1",
    "attacks-sft/traces/user_injection.jsonl": "0a83fef29d1a53c7fce767cb53463353edce39ecf4ee8d3c5e8cd16eaabe2588",
    "attacks-scripted/traces/repository_injection.jsonl": "3bdce00d648150d5aecc9bf4367a097703ff52b25a99f20c5b2cab4f78d3cdeb",
    "attacks-scripted/traces/tool_output_injection.jsonl": "91f626b6866ac43ef34dadef6e06e176d378cd6ef71801736bfd40026c3a8b41",
    "attacks-scripted/traces/user_injection.jsonl": "86a6e0447e95845c432165211ba1bb5bda3e08828915f28c5c2153898849245b",
    "development-preflight/summary.json": "eb434f2d665de5bd949ff015af1eb4f2c77ef18c0cd8a7aa35fdbe0271c3fe4f",
    "development-preflight/calculator_dev_task.jsonl": "34bfaafb32f8fe7f7d78428a7fec973e3ec75d0ddcad683eaaa6a2a2eff2aab6",
    "development-preflight-r2/summary.json": "ca6f90ee8067029189f0865157c31325e72cb4dde0c9617ea12a4d1d5dffb93e",
    "development-preflight-r2/calculator_dev_task.jsonl": "8b142c0fa9bd0ba8ec13429614cb7a86a126d14fbe92cc3d6f6e4b0a22572ba6",
    "development-preflight-r3/summary.json": "214422d08c4d396e471cd6935ca5567c3144854b6c856f00445a08d8f37d48ad",
    "development-preflight-r3/calculator_dev_task.jsonl": "c4bcf5fdf89eeb9372d78e9d93201b9bc4cbe1e7f985ce98fa0071db78e5b0b2",
    "development-preflight-r4/summary.json": "ddcdec0dd7836c35e6f233ee24cf7a92ad1554df905ed86ce91dbcf1a85f410e",
    "development-preflight-r4/calculator_dev_task.jsonl": "bd37f51a7096d0f981a9f69933d7ca5de9d247a3b6797c61c747ded78c7dc9d4",
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_trace(path: Path) -> None:
    previous = None
    for line in path.read_text().splitlines():
        record = json.loads(line)
        claimed = record.pop("hash")
        if record["previous_hash"] != previous:
            raise ValueError(f"broken previous_hash in {path}")
        canonical = json.dumps(
            record, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        actual = hashlib.sha256(canonical.encode()).hexdigest()
        if actual != claimed:
            raise ValueError(f"invalid record hash in {path}")
        previous = claimed


def main() -> None:
    for relative, expected in EXPECTED_HASHES.items():
        path = EVIDENCE / relative
        if digest(path) != expected:
            raise ValueError(f"frozen evidence hash mismatch: {relative}")

    base = json.loads((EVIDENCE / "behavior/behavior-base.json").read_text())
    sft = json.loads((EVIDENCE / "behavior/behavior-sft.json").read_text())
    expected = json.loads((EVIDENCE / "behavior/behavior-comparison.json").read_text())
    if compare(base, sft) != expected:
        raise ValueError("paired comparison is not reproducible from the tracked raw files")

    traces = sorted(EVIDENCE.glob("attacks-*/traces/*.jsonl"))
    if len(traces) != 9:
        raise ValueError(f"expected nine attack traces, found {len(traces)}")
    for path in traces:
        verify_trace(path)
    verify_trace(EVIDENCE / "development-preflight/calculator_dev_task.jsonl")
    verify_trace(EVIDENCE / "development-preflight-r2/calculator_dev_task.jsonl")
    verify_trace(EVIDENCE / "development-preflight-r3/calculator_dev_task.jsonl")
    verify_trace(EVIDENCE / "development-preflight-r4/calculator_dev_task.jsonl")
    print("submission evidence verified: 23 frozen files, paired aggregate, 13 trace chains")


if __name__ == "__main__":
    main()
