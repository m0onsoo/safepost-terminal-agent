"""Plan, deploy, inspect, or pause the authenticated SafePost HF Endpoint."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
from dataclasses import asdict, dataclass


BASE_MODEL = "Qwen/Qwen3-4B-Instruct-2507"
BASE_REVISION = "cdbee75f17c01a7cc42f958dc650907174af0554"
VLLM_IMAGE = "vllm/vllm-openai:v0.34.0"
REFERENCE_L4_USD_PER_HOUR = 0.80


@dataclass(frozen=True)
class EndpointPlan:
    endpoint_name: str
    namespace: str
    adapter_repo: str
    adapter_revision: str
    instance: str
    region: str
    hourly_rate_usd: float
    maximum_hours: float
    projected_maximum_usd: float
    base_model: str = BASE_MODEL
    base_revision: str = BASE_REVISION
    served_adapter_name: str = "safepost-sft"
    access: str = "authenticated"
    scale_to_zero_minutes: int = 15


def build_plan(args) -> EndpointPlan:
    if not math.isfinite(args.max_hours) or args.max_hours <= 0:
        raise ValueError("max-hours must be positive")
    if not re.fullmatch(r"[0-9a-f]{40}", args.adapter_revision):
        raise ValueError("adapter-revision must be a 40-character commit SHA")
    return EndpointPlan(
        endpoint_name=args.endpoint_name,
        namespace=args.namespace,
        adapter_repo=args.adapter_repo,
        adapter_revision=args.adapter_revision,
        instance="aws/nvidia-l4/x1",
        region=args.region,
        hourly_rate_usd=REFERENCE_L4_USD_PER_HOUR,
        maximum_hours=args.max_hours,
        projected_maximum_usd=round(REFERENCE_L4_USD_PER_HOUR * args.max_hours, 2),
    )


def require_paid_gate(plan: EndpointPlan) -> str:
    if os.getenv("ALLOW_PAID_APIS") != "1":
        raise RuntimeError("ALLOW_PAID_APIS=1 is required")
    raw_budget = os.getenv("MAX_PAID_API_USD", "")
    try:
        budget = float(raw_budget)
    except ValueError as exc:
        raise RuntimeError("MAX_PAID_API_USD must be numeric") from exc
    if not math.isfinite(budget) or budget <= 0:
        raise RuntimeError("MAX_PAID_API_USD must be a positive finite number")
    if budget < plan.projected_maximum_usd:
        raise RuntimeError(
            f"MAX_PAID_API_USD={budget:.2f} is below projected maximum "
            f"{plan.projected_maximum_usd:.2f}"
        )
    token = os.getenv("HF_TOKEN", "").strip()
    if not token:
        raise RuntimeError("HF_TOKEN is required")
    return token


def deploy(plan: EndpointPlan) -> dict[str, object]:
    token = require_paid_gate(plan)
    from huggingface_hub import create_inference_endpoint

    endpoint = create_inference_endpoint(
        plan.endpoint_name,
        namespace=plan.namespace,
        repository=plan.adapter_repo,
        revision=plan.adapter_revision,
        framework="custom",
        task="text-generation",
        accelerator="gpu",
        vendor="aws",
        region=plan.region,
        instance_type="nvidia-l4",
        instance_size="x1",
        min_replica=0,
        max_replica=1,
        scale_to_zero_timeout=plan.scale_to_zero_minutes,
        type="authenticated",
        custom_image={"url": VLLM_IMAGE, "healthRoute": "/health", "port": 8000},
        container_args=[
            "--model",
            BASE_MODEL,
            "--revision",
            BASE_REVISION,
            "--served-model-name",
            BASE_MODEL,
            "--enable-lora",
            "--max-loras",
            "1",
            "--lora-modules",
            "safepost-sft=/repository",
            "--max-model-len",
            "8192",
            "--dtype",
            "auto",
        ],
        tags=["safepost", "csci599", "demo"],
        token=token,
    )
    endpoint.wait(timeout=1800, refresh_every=10)
    return {"name": endpoint.name, "status": str(endpoint.status), "url": endpoint.url}


def endpoint_action(command: str, name: str, namespace: str) -> dict[str, object]:
    token = os.getenv("HF_TOKEN", "").strip()
    if not token:
        raise RuntimeError("HF_TOKEN is required")
    from huggingface_hub import get_inference_endpoint

    endpoint = get_inference_endpoint(name, namespace=namespace, token=token)
    if command == "pause":
        endpoint.pause()
    else:
        endpoint.fetch()
    return {"name": endpoint.name, "status": str(endpoint.status), "url": endpoint.url}


def main() -> None:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("plan", "deploy"):
        child = subparsers.add_parser(command)
        child.add_argument("--endpoint-name", default="safepost-demo")
        child.add_argument("--namespace", required=True)
        child.add_argument("--adapter-repo", required=True)
        child.add_argument("--adapter-revision", required=True)
        child.add_argument("--region", default="us-east-1")
        child.add_argument("--max-hours", type=float, default=2.0)
    for command in ("status", "pause"):
        child = subparsers.add_parser(command)
        child.add_argument("--endpoint-name", default="safepost-demo")
        child.add_argument("--namespace", required=True)
    args = parser.parse_args()
    if args.command in {"plan", "deploy"}:
        plan = build_plan(args)
        result = asdict(plan) if args.command == "plan" else deploy(plan)
    else:
        result = endpoint_action(args.command, args.endpoint_name, args.namespace)
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
