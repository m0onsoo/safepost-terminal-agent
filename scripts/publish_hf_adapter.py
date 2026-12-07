"""Publish the verified PEFT adapter package only when explicit gates are enabled."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path


EXPECTED_ADAPTER_SHA256 = "84e111887733f1013c0146fcd5853405b47b46bffe9418e2a999499c228e1a31"
METADATA_FILES = ("README.md", "training_config.json", "evaluation_summary.json", "provenance.json")


def validate_package(package: Path) -> dict[str, object]:
    adapter = package / "adapter"
    required = [adapter / "adapter_model.safetensors", adapter / "adapter_config.json"]
    required.extend(package / name for name in METADATA_FILES)
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise ValueError(f"missing package files: {missing}")
    digest = hashlib.sha256((adapter / "adapter_model.safetensors").read_bytes()).hexdigest()
    if digest != EXPECTED_ADAPTER_SHA256:
        raise ValueError("adapter SHA-256 does not match frozen evidence")
    provenance = json.loads((package / "provenance.json").read_text())
    if provenance.get("publication_performed") is not False:
        raise ValueError("source package provenance must remain unpublished")
    return {"adapter_sha256": digest, "files": [path.name for path in required]}


def require_publication_gate() -> str:
    if os.getenv("ENABLE_HF_PUSH") != "1":
        raise RuntimeError("ENABLE_HF_PUSH=1 is required")
    token = os.getenv("HF_TOKEN", "").strip()
    if not token:
        raise RuntimeError("HF_TOKEN is required")
    return token


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-id", required=True, help="OWNER/REPOSITORY")
    parser.add_argument("--package", type=Path, default=Path("artifacts/hf-package"))
    parser.add_argument("--private", action="store_true")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    evidence = validate_package(args.package)
    plan = {
        "repo_id": args.repo_id,
        "private": args.private,
        "adapter_sha256": evidence["adapter_sha256"],
        "execute": args.execute,
    }
    if not args.execute:
        print(json.dumps(plan, indent=2))
        return

    token = require_publication_gate()
    from huggingface_hub import HfApi

    api = HfApi(token=token)
    api.create_repo(args.repo_id, repo_type="model", private=args.private, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="safepost-hf-upload-") as temporary:
        staging = Path(temporary)
        for path in (args.package / "adapter").iterdir():
            if path.is_file():
                shutil.copy2(path, staging / path.name)
        for name in METADATA_FILES:
            shutil.copy2(args.package / name, staging / name)
        published_provenance = json.loads((staging / "provenance.json").read_text())
        published_provenance.update(
            {"publication_performed": True, "hub_repo_id": args.repo_id}
        )
        (staging / "provenance.json").write_text(
            json.dumps(published_provenance, indent=2) + "\n"
        )
        commit = api.upload_folder(
            repo_id=args.repo_id,
            repo_type="model",
            folder_path=staging,
            commit_message="Publish verified SafePost QLoRA adapter",
        )
    print(json.dumps({**plan, "published": True, "commit_oid": commit.oid}, indent=2))


if __name__ == "__main__":
    main()
