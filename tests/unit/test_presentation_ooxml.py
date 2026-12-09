import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest


PPTX = Path(__file__).parents[2] / "deliverables" / "TECHNICAL_PRESENTATION.pptx"
pytestmark = pytest.mark.skipif(
    not PPTX.exists(), reason="presentation is submitted separately from the source repository"
)
NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
}
SLIDE_WIDTH = 12_191_695
SLIDE_HEIGHT = 6_858_000


def test_final_deck_has_twelve_bounded_visual_slides() -> None:
    with zipfile.ZipFile(PPTX) as archive:
        assert archive.testzip() is None
        slides = [
            name
            for name in archive.namelist()
            if name.startswith("ppt/slides/slide") and name.endswith(".xml")
        ]
        assert len(slides) == 12
        for name in slides:
            root = ET.fromstring(archive.read(name))
            assert len(root.findall(".//p:sp", NS)) >= 15
            for transform in root.findall(".//p:sp/p:spPr/a:xfrm", NS):
                offset = transform.find("a:off", NS)
                extent = transform.find("a:ext", NS)
                assert offset is not None and extent is not None
                x, y = int(offset.get("x")), int(offset.get("y"))
                width, height = int(extent.get("cx")), int(extent.get("cy"))
                assert 0 <= x < SLIDE_WIDTH and 0 <= y < SLIDE_HEIGHT
                assert x + width <= SLIDE_WIDTH and y + height <= SLIDE_HEIGHT


def test_results_slide_contains_real_comparison_labels() -> None:
    with zipfile.ZipFile(PPTX) as archive:
        root = ET.fromstring(archive.read("ppt/slides/slide9.xml"))
    text = " ".join(node.text or "" for node in root.findall(".//a:t", NS))
    for expected in ("Initial valid", "Recovery valid", "Base", "SFT", "19 improved"):
        assert expected in text
