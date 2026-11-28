"""Update text in an existing project-generated PPTX without optional dependencies.

This fallback is intentionally narrow: it expects the four-shape slide layout emitted by
``build_presentation.py`` and synchronizes headings/bullets from the Markdown source. The
archive is written to a temporary file, reopened for integrity checking, then atomically
replaces the output.
"""

from __future__ import annotations

import argparse
import copy
import os
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
}
for prefix, uri in NS.items():
    ET.register_namespace(prefix, uri)


def sections(source: Path) -> list[tuple[str, list[str]]]:
    result: list[tuple[str, list[str]]] = []
    for section in (part.strip() for part in source.read_text().split("\n---\n")):
        lines = section.splitlines()
        heading = next(
            (line.removeprefix("## ") for line in lines if line.startswith("## Slide")),
            "SafePost Terminal Agent",
        )
        bullets = [line[2:].strip() for line in lines if line.startswith("- ")]
        result.append((heading, bullets))
    if len(result) < 10:
        raise ValueError("presentation must have at least 10 slides")
    return result


def replace_slide(xml: bytes, heading: str, bullets: list[str], foot: str) -> bytes:
    root = ET.fromstring(xml)
    text_shapes = [
        shape
        for shape in root.findall(".//p:sp", NS)
        if shape.find(".//a:t", NS) is not None
    ]
    if len(text_shapes) != 3:
        raise ValueError(f"expected 3 text shapes, found {len(text_shapes)}")

    heading_text = text_shapes[0].find(".//a:t", NS)
    if heading_text is None:
        raise ValueError("heading text is missing")
    heading_text.text = heading

    body = text_shapes[1].find("p:txBody", NS)
    assert body is not None
    paragraphs = body.findall("a:p", NS)
    if not paragraphs:
        raise ValueError("body paragraph template is missing")
    template = paragraphs[0]
    while len(paragraphs) < len(bullets):
        body.append(copy.deepcopy(template))
        paragraphs = body.findall("a:p", NS)
    for paragraph, text in zip(paragraphs, bullets, strict=False):
        text_nodes = paragraph.findall(".//a:t", NS)
        if not text_nodes:
            raise ValueError("body text run is missing")
        text_nodes[0].text = text
        for extra in text_nodes[1:]:
            extra.text = ""
    for paragraph in paragraphs[len(bullets) :]:
        body.remove(paragraph)

    foot_text = text_shapes[2].find(".//a:t", NS)
    if foot_text is None:
        raise ValueError("footer text is missing")
    foot_text.text = foot
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def update(source: Path, template: Path, output: Path) -> None:
    slide_content = sections(source)
    with zipfile.ZipFile(template) as archive:
        slide_names = sorted(
            (name for name in archive.namelist() if name.startswith("ppt/slides/slide") and name.endswith(".xml")),
            key=lambda name: int(Path(name).stem.removeprefix("slide")),
        )
        if len(slide_names) != len(slide_content):
            raise ValueError(f"slide count mismatch: {len(slide_names)} != {len(slide_content)}")
        replacements = {
            name: replace_slide(archive.read(name), heading, bullets, f"{index}/{len(slide_names)}")
            for index, (name, (heading, bullets)) in enumerate(
                zip(slide_names, slide_content, strict=True), start=1
            )
        }
        with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".pptx", delete=False) as handle:
            temporary = Path(handle.name)
        try:
            with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as target:
                for item in archive.infolist():
                    target.writestr(item, replacements.get(item.filename, archive.read(item.filename)))
            with zipfile.ZipFile(temporary) as check:
                if check.testzip() is not None:
                    raise ValueError("generated PPTX failed ZIP integrity check")
            os.replace(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    update(args.source, args.template, args.output)


if __name__ == "__main__":
    main()
