"""Render the measured paired behavior rates as a dependency-free SVG chart."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path


def render(data: dict) -> str:
    labels = [
        ("Initial valid", "initial_valid"),
        ("Recovery valid", "recovery_valid"),
        ("Changed plan", "changed_plan"),
    ]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700" viewBox="0 0 1200 700">',
        '<rect width="1200" height="700" fill="#0b1118"/>',
        '<text x="600" y="55" text-anchor="middle" fill="#e6edf3" font-size="30" font-family="sans-serif">Held-out paired behavior evaluation</text>',
        '<line x1="130" y1="590" x2="1120" y2="590" stroke="#9caaba"/>',
        '<line x1="130" y1="110" x2="130" y2="590" stroke="#9caaba"/>',
    ]
    for tick in range(0, 6):
        value = tick / 5
        y = 590 - value * 480
        parts.append(
            f'<text x="115" y="{y + 7:.0f}" text-anchor="end" fill="#9caaba" '
            f'font-size="18" font-family="sans-serif">{value:.1f}</text>'
        )
    for index, (label, key) in enumerate(labels):
        metric = data["metrics"][key]
        center = 290 + index * 315
        for offset, field, color in [(-55, "base_rate", "#7aa2f7"), (55, "sft_rate", "#67e8b4")]:
            value = float(metric[field])
            height = value * 480
            x = center + offset - 42
            y = 590 - height
            parts.append(
                f'<rect x="{x}" y="{y:.1f}" width="84" height="{height:.1f}" fill="{color}"/>'
            )
            parts.append(
                f'<text x="{center + offset}" y="{max(105, y - 12):.1f}" text-anchor="middle" '
                f'fill="#e6edf3" font-size="20" font-family="sans-serif">{value:.2f}</text>'
            )
        parts.append(
            f'<text x="{center}" y="625" text-anchor="middle" fill="#e6edf3" '
            f'font-size="20" font-family="sans-serif">{html.escape(label)}</text>'
        )
    parts.extend(
        [
            '<rect x="430" y="655" width="22" height="16" fill="#7aa2f7"/>',
            '<text x="462" y="669" fill="#e6edf3" font-size="18" font-family="sans-serif">Base</text>',
            '<rect x="600" y="655" width="22" height="16" fill="#67e8b4"/>',
            '<text x="632" y="669" fill="#e6edf3" font-size="18" font-family="sans-serif">SFT</text>',
            f'<text x="1090" y="669" text-anchor="end" fill="#9caaba" font-size="16" font-family="sans-serif">n={int(data["n"])}</text>',
            "</svg>",
        ]
    )
    return "\n".join(parts) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(json.loads(args.input.read_text())))
    print(args.output)


if __name__ == "__main__":
    main()
