"""Check the colours of the figures, with and without colour blindness."""

import itertools
import re
from pathlib import Path

import pytest

from checks.colour import VISIONS, contrast, difference, parse, seen

DOCS: Path = Path(__file__).resolve().parents[1] / "docs"
SCHEMES: list[str] = [":root", '[data-md-color-scheme="slate"]']
# The pairs of colours that the figures put on each other.
TEXT: list[tuple[str, str]] = [
    *itertools.product(("ink", "muted"), ("surface", "node")),
    ("ink", "bad-tint"),
    *(("on", fill) for fill in ("blue", "orange", "teal", "bad", "muted")),
]
SHAPES: list[tuple[str, str]] = [
    *((mark, "surface") for mark in ("blue", "orange", "teal", "bad", "muted", "edge")),
    ("edge", "node"),
    ("blue", "node"),
    ("bad", "bad-tint"),
    ("edge", "bad-tint"),
]


def colours(selector: str) -> dict[str, str]:
    css: str = (DOCS / "stylesheets" / "figures.css").read_text()
    block: str = css[css.index(f"{selector} {{") :].split("}")[0]
    return dict(re.findall(r"--fig-([\w-]+): (#\w{6});", block))


@pytest.mark.parametrize("vision", VISIONS)
@pytest.mark.parametrize("selector", SCHEMES)
def test_figure_colours_have_enough_contrast(selector: str, vision: str) -> None:
    colour: dict[str, str] = colours(selector)
    for pairs, minimum in ((TEXT, 4.5), (SHAPES, 3.0)):
        for front, back in pairs:
            ratio: float = contrast(
                seen(parse(colour[front]), vision), seen(parse(colour[back]), vision)
            )
            assert ratio >= minimum, (front, back, round(ratio, 2))


# Charts use blue, orange and teal for their series, and label every bar as well. Those
# labels are what people with tritanopia, which is rare, rely on to tell blue from teal.
@pytest.mark.parametrize("vision", ["typical vision", "protanopia", "deuteranopia"])
@pytest.mark.parametrize("selector", SCHEMES)
def test_chart_series_look_different(selector: str, vision: str) -> None:
    colour: dict[str, str] = colours(selector)
    for first, second in itertools.combinations(("blue", "orange", "teal"), 2):
        pair: float = difference(
            seen(parse(colour[first]), vision), seen(parse(colour[second]), vision)
        )
        assert pair >= 0.1, (first, second, round(pair, 3))


def test_figures_take_their_colours_from_the_page() -> None:
    for path in (DOCS / "assets" / "figures").glob("*.svg"):
        assert not re.findall(r"#[0-9a-fA-F]{6}\b", path.read_text()), path.name


def test_colour_arithmetic() -> None:
    assert contrast(parse("#000000"), parse("#ffffff")) == pytest.approx(21)
    assert difference(parse("#000000"), parse("#ffffff")) == pytest.approx(1, abs=1e-3)
    for vision in VISIONS:  # A grey looks the same to everyone.
        assert seen(parse("#808080"), vision) == pytest.approx(parse("#808080"), abs=1e-5)
