"""Apply a card-based visual system to the generated deck using only stdlib OOXML."""

from __future__ import annotations

import argparse
import copy
import os
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from scripts.update_presentation_ooxml import NS, sections


EMU = 914_400
COLORS = {
    "green": "67E8B4",
    "blue": "69B7FF",
    "orange": "FFB86B",
    "red": "FF7B72",
    "card": "152331",
    "line": "2A4052",
    "text": "E6EDF3",
    "muted": "B7C4D0",
}


def emu(inches: float) -> int:
    return int(inches * EMU)


def text_shapes(tree: ET.Element) -> list[ET.Element]:
    return [
        shape
        for shape in tree.findall("p:sp", NS)
        if shape.find(".//a:t", NS) is not None
    ]


def shape_name(shape: ET.Element) -> str:
    node = shape.find("p:nvSpPr/p:cNvPr", NS)
    return node.get("name", "") if node is not None else ""


def set_id(shape: ET.Element, shape_id: int, name: str) -> None:
    node = shape.find("p:nvSpPr/p:cNvPr", NS)
    assert node is not None
    node.set("id", str(shape_id))
    node.set("name", name)


def set_position(shape: ET.Element, x: float, y: float, w: float, h: float) -> None:
    xfrm = shape.find("p:spPr/a:xfrm", NS)
    assert xfrm is not None
    off, ext = xfrm.find("a:off", NS), xfrm.find("a:ext", NS)
    assert off is not None and ext is not None
    off.set("x", str(emu(x)))
    off.set("y", str(emu(y)))
    ext.set("cx", str(emu(w)))
    ext.set("cy", str(emu(h)))


def set_shape_fill(shape: ET.Element, color: str, line: str | None = None) -> None:
    props = shape.find("p:spPr", NS)
    assert props is not None
    for child in list(props):
        if child.tag in {f"{{{NS['a']}}}solidFill", f"{{{NS['a']}}}noFill", f"{{{NS['a']}}}ln"}:
            props.remove(child)
    geom = props.find("a:prstGeom", NS)
    assert geom is not None
    geom.set("prst", "roundRect")
    fill = ET.Element(f"{{{NS['a']}}}solidFill")
    ET.SubElement(fill, f"{{{NS['a']}}}srgbClr", {"val": color})
    props.append(fill)
    outline = ET.Element(f"{{{NS['a']}}}ln", {"w": "12700"})
    outline_fill = ET.SubElement(outline, f"{{{NS['a']}}}solidFill")
    ET.SubElement(outline_fill, f"{{{NS['a']}}}srgbClr", {"val": line or color})
    props.append(outline)


def set_text(shape: ET.Element, value: str, size: int, color: str, bold: bool = False) -> None:
    body = shape.find("p:txBody", NS)
    assert body is not None
    paragraphs = body.findall("a:p", NS)
    template = copy.deepcopy(paragraphs[0])
    for paragraph in paragraphs:
        body.remove(paragraph)
    nodes = template.findall(".//a:t", NS)
    assert nodes
    nodes[0].text = value
    for extra in nodes[1:]:
        extra.text = ""
    props = template.find("a:pPr", NS)
    if props is None:
        props = ET.Element(f"{{{NS['a']}}}pPr")
        template.insert(0, props)
    run_props = props.find("a:defRPr", NS)
    if run_props is None:
        run_props = ET.SubElement(props, f"{{{NS['a']}}}defRPr")
    run_props.set("sz", str(size * 100))
    run_props.set("b", "1" if bold else "0")
    for old in run_props.findall("a:solidFill", NS):
        run_props.remove(old)
    fill = ET.SubElement(run_props, f"{{{NS['a']}}}solidFill")
    ET.SubElement(fill, f"{{{NS['a']}}}srgbClr", {"val": color})
    body_pr = body.find("a:bodyPr", NS)
    assert body_pr is not None
    body_pr.set("wrap", "square")
    body.append(template)


def add_card(
    tree: ET.Element,
    background_template: ET.Element,
    text_template: ET.Element,
    shape_id: int,
    text: str,
    position: tuple[float, float, float, float],
    accent: str,
    font_size: int,
) -> None:
    x, y, w, h = position
    background = copy.deepcopy(background_template)
    set_id(background, shape_id, f"Card {shape_id}")
    set_position(background, x, y, w, h)
    set_shape_fill(background, COLORS["card"], COLORS["line"])
    tree.append(background)

    stripe = copy.deepcopy(background_template)
    set_id(stripe, shape_id + 1, f"Card accent {shape_id}")
    set_position(stripe, x, y, w, 0.08)
    set_shape_fill(stripe, accent, accent)
    tree.append(stripe)

    textbox = copy.deepcopy(text_template)
    set_id(textbox, shape_id + 2, f"Card text {shape_id}")
    set_position(textbox, x + 0.22, y + 0.22, w - 0.44, h - 0.4)
    set_text(textbox, text, font_size, COLORS["text"])
    tree.append(textbox)


def add_arrow(
    tree: ET.Element, text_template: ET.Element, shape_id: int, x: float, y: float
) -> None:
    arrow = copy.deepcopy(text_template)
    set_id(arrow, shape_id, f"Flow arrow {shape_id}")
    set_position(arrow, x, y, 0.35, 0.5)
    set_text(arrow, "→", 23, COLORS["green"], True)
    tree.append(arrow)


def add_plain_text(
    tree: ET.Element,
    text_template: ET.Element,
    shape_id: int,
    text: str,
    position: tuple[float, float, float, float],
    size: int,
    color: str,
    bold: bool = False,
) -> None:
    shape = copy.deepcopy(text_template)
    set_id(shape, shape_id, f"Label {shape_id}")
    set_position(shape, *position)
    set_text(shape, text, size, color, bold)
    tree.append(shape)


def add_result_chart(
    tree: ET.Element, background_template: ET.Element, text_template: ET.Element
) -> None:
    panel = copy.deepcopy(background_template)
    set_id(panel, 410, "Frozen result chart")
    set_position(panel, 7.05, 1.55, 5.45, 4.77)
    set_shape_fill(panel, "101B25", COLORS["line"])
    tree.append(panel)
    add_plain_text(
        tree,
        text_template,
        411,
        "FROZEN PAIRED RATES (%)",
        (7.35, 1.8, 4.7, 0.35),
        11,
        COLORS["muted"],
        True,
    )
    groups = [("Initial valid", 2.32), ("Recovery valid", 3.68)]
    for offset, (label, y) in enumerate(groups):
        add_plain_text(
            tree,
            text_template,
            420 + offset * 20,
            label,
            (7.35, y - 0.28, 2.2, 0.3),
            12,
            COLORS["text"],
            True,
        )
        for row, (series, value, color) in enumerate(
            [("Base", 5, COLORS["muted"]), ("SFT", 100, COLORS["green"])]
        ):
            bar_y = y + row * 0.43
            add_plain_text(
                tree,
                text_template,
                421 + offset * 20 + row * 3,
                series,
                (7.35, bar_y, 0.62, 0.28),
                10,
                COLORS["muted"],
            )
            track = copy.deepcopy(background_template)
            set_id(track, 422 + offset * 20 + row * 3, f"Bar track {offset}-{row}")
            set_position(track, 8.0, bar_y + 0.02, 3.65, 0.2)
            set_shape_fill(track, "243441", "243441")
            tree.append(track)
            bar = copy.deepcopy(background_template)
            set_id(bar, 423 + offset * 20 + row * 3, f"Bar value {offset}-{row}")
            set_position(bar, 8.0, bar_y + 0.02, max(0.08, 3.65 * value / 100), 0.2)
            set_shape_fill(bar, color, color)
            tree.append(bar)
            add_plain_text(
                tree,
                text_template,
                424 + offset * 20 + row * 3,
                f"{value}%",
                (11.78, bar_y - 0.02, 0.55, 0.3),
                10,
                color,
                True,
            )
    add_plain_text(
        tree,
        text_template,
        470,
        "Changed plan   Base 0%  ·  SFT 0%",
        (7.35, 5.22, 4.55, 0.4),
        12,
        COLORS["orange"],
        True,
    )
    add_plain_text(
        tree,
        text_template,
        471,
        "19 improved · 0 regressed · n=20 paired prompts",
        (7.35, 5.68, 4.7, 0.38),
        10,
        COLORS["muted"],
    )


def style_slide(xml: bytes, slide_number: int, heading: str, bullets: list[str]) -> bytes:
    root = ET.fromstring(xml)
    tree = root.find(".//p:spTree", NS)
    assert tree is not None
    shapes = tree.findall("p:sp", NS)
    by_name = {shape_name(shape): shape for shape in shapes}
    heading_shape = by_name.get("TextBox 2")
    footer_shape = by_name.get("TextBox 4")
    body_shape = by_name.get("TextBox 3") or next(
        (shape for shape in shapes if shape_name(shape).startswith("Card text")), None
    )
    background_template = by_name.get("Rectangle 1")
    if any(item is None for item in (heading_shape, footer_shape, body_shape, background_template)):
        raise ValueError(f"slide {slide_number}: required template shapes are missing")
    assert heading_shape is not None
    assert footer_shape is not None
    assert body_shape is not None
    assert background_template is not None
    cleanup_prefixes = (
        "Card ",
        "Card accent ",
        "Card text ",
        "Flow arrow ",
        "Label ",
        "Bar track ",
        "Bar value ",
        "Frozen result chart",
    )
    for shape in list(shapes):
        if shape_name(shape).startswith(cleanup_prefixes):
            tree.remove(shape)
    display_heading = heading.split("—", 1)[-1].strip()
    set_text(heading_shape, display_heading, 27, COLORS["text"], True)
    set_text(footer_shape, f"{slide_number}/12", 10, "788C9B")
    if body_shape in tree:
        tree.remove(body_shape)

    accents = {
        1: COLORS["green"],
        2: COLORS["blue"],
        3: COLORS["blue"],
        4: COLORS["green"],
        5: COLORS["orange"],
        6: COLORS["green"],
        7: COLORS["blue"],
        8: COLORS["blue"],
        9: COLORS["green"],
        10: COLORS["red"],
        11: COLORS["orange"],
        12: COLORS["green"],
    }
    accent = accents[slide_number]
    flow_slides = {2, 4, 6, 8}
    if slide_number == 9:
        positions = [(0.8, 1.55 + i * 1.25, 5.95, 1.02) for i in range(len(bullets))]
        font_size = 14
    elif slide_number in flow_slides:
        positions = [(0.68 + i * 3.12, 2.02, 2.72, 3.4) for i in range(len(bullets))]
        font_size = 14
    else:
        positions = [
            (0.82, 1.62, 5.75, 2.12),
            (6.78, 1.62, 5.75, 2.12),
            (0.82, 3.98, 5.75, 2.12),
            (6.78, 3.98, 5.75, 2.12),
        ][: len(bullets)]
        font_size = 16 if slide_number != 1 else 18

    for index, (bullet, position) in enumerate(zip(bullets, positions, strict=True), 1):
        label = f"{index:02d}  {bullet}"
        add_card(
            tree,
            background_template,
            body_shape,
            100 + index * 10,
            label,
            position,
            accent,
            font_size,
        )
        if slide_number in flow_slides and index < len(bullets):
            add_arrow(tree, body_shape, 300 + index, position[0] + position[2] + 0.07, 3.35)
    if slide_number == 1:
        add_plain_text(
            tree,
            body_shape,
            390,
            "SAFEPOST TERMINAL AGENT  ·  USC CSCI 599 CAPSTONE",
            (0.82, 0.2, 6.8, 0.28),
            10,
            COLORS["green"],
            True,
        )
    if slide_number == 9:
        add_result_chart(tree, background_template, body_shape)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def style(source: Path, template: Path, output: Path) -> None:
    content = sections(source)
    with zipfile.ZipFile(template) as archive:
        slide_names = sorted(
            (
                name
                for name in archive.namelist()
                if name.startswith("ppt/slides/slide") and name.endswith(".xml")
            ),
            key=lambda name: int(Path(name).stem.removeprefix("slide")),
        )
        if len(slide_names) != len(content):
            raise ValueError("source and PPTX slide counts differ")
        replacements = {
            name: style_slide(archive.read(name), index, heading, bullets)
            for index, (name, (heading, bullets)) in enumerate(
                zip(slide_names, content, strict=True), 1
            )
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".pptx", delete=False) as handle:
            temporary = Path(handle.name)
        try:
            with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as target:
                for item in archive.infolist():
                    target.writestr(item, replacements.get(item.filename, archive.read(item.filename)))
            with zipfile.ZipFile(temporary) as check:
                bad = check.testzip()
                if bad is not None:
                    raise ValueError(f"generated PPTX has a corrupt member: {bad}")
            os.replace(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    style(args.source, args.template, args.output)


if __name__ == "__main__":
    main()
