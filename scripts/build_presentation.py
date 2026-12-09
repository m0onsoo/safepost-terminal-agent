from __future__ import annotations

import argparse
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import ChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


def build(source: Path, output: Path) -> None:
    sections = [s.strip() for s in source.read_text().split("\n---\n")]
    title = sections[0].splitlines()[0].removeprefix("# ")
    slides = []
    for section in sections:
        lines = section.splitlines()
        heading = next((line.lstrip("# ") for line in lines if line.startswith("## Slide")), title)
        bullets = [line[2:].strip() for line in lines if line.startswith("- ")]
        slides.append((heading, bullets))
    if len(slides) < 10:
        raise ValueError("presentation must have at least 10 slides")
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    for number, (heading, bullets) in enumerate(slides, 1):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        background = slide.background.fill
        background.solid()
        background.fore_color.rgb = RGBColor(11, 17, 24)
        accent = slide.shapes.add_shape(1, Inches(0.45), Inches(0.55), Inches(0.12), Inches(1.0))
        accent.fill.solid()
        accent.fill.fore_color.rgb = RGBColor(103, 232, 180)
        accent.line.fill.background()
        box = slide.shapes.add_textbox(Inches(0.8), Inches(0.55), Inches(11.8), Inches(1.0))
        p = box.text_frame.paragraphs[0]
        p.text = heading
        p.font.size = Pt(27)
        p.font.bold = True
        p.font.color.rgb = RGBColor(230, 237, 243)
        has_results_chart = "Evaluation Results and Metrics" in heading
        body_width = 5.9 if has_results_chart else 11.2
        body = slide.shapes.add_textbox(
            Inches(1.0), Inches(1.7), Inches(body_width), Inches(4.9)
        ).text_frame
        body.clear()
        for i, item in enumerate(bullets):
            p = body.paragraphs[0] if i == 0 else body.add_paragraph()
            p.text = item
            p.font.size = Pt(19)
            p.font.color.rgb = RGBColor(205, 214, 223)
            p.space_after = Pt(15)
            p.level = 0
        if has_results_chart:
            # Frozen values from deliverables/EVALUATION_SUMMARY.json. This
            # project-specific chart is regenerated only after paired evidence exists.
            data = ChartData()
            data.categories = ["Initial valid", "Recovery valid", "Changed plan"]
            data.add_series("Base", (5, 5, 0))
            data.add_series("SFT", (100, 100, 0))
            chart = slide.shapes.add_chart(
                XL_CHART_TYPE.COLUMN_CLUSTERED,
                Inches(7.15),
                Inches(1.75),
                Inches(5.55),
                Inches(4.65),
                data,
            ).chart
            chart.has_legend = True
            chart.legend.position = XL_LEGEND_POSITION.BOTTOM
            chart.legend.include_in_layout = False
            chart.value_axis.minimum_scale = 0
            chart.value_axis.maximum_scale = 100
            chart.value_axis.major_unit = 20
            chart.value_axis.has_major_gridlines = True
            chart.has_title = True
            chart.chart_title.text_frame.text = "Frozen paired rates (%)"
        foot = slide.shapes.add_textbox(
            Inches(11.8), Inches(6.95), Inches(0.8), Inches(0.3)
        ).text_frame.paragraphs[0]
        foot.text = f"{number}/{len(slides)}"
        foot.alignment = PP_ALIGN.RIGHT
        foot.font.size = Pt(10)
        foot.font.color.rgb = RGBColor(120, 140, 155)
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(output)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.source, args.output)


if __name__ == "__main__":
    main()
