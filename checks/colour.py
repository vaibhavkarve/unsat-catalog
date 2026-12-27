"""Contrast of colours, as people with and without colour blindness see them."""

from collections.abc import Sequence
from typing import TypeAlias

RGB: TypeAlias = tuple[float, float, float]
"""Red, green and blue in linear light, each from 0 to 1."""

VISIONS: dict[str, tuple[RGB, RGB, RGB] | None] = {
    # The matrices of Machado, Oliveira and Fernandes (2009) for complete colour blindness.
    "typical vision": None,
    "protanopia": (
        (0.152286, 1.052583, -0.204868),
        (0.114503, 0.786281, 0.099216),
        (-0.003882, -0.048116, 1.051998),
    ),
    "deuteranopia": (
        (0.367322, 0.860646, -0.227968),
        (0.280085, 0.672501, 0.047413),
        (-0.011820, 0.042940, 0.968881),
    ),
    "tritanopia": (
        (1.255528, -0.076749, -0.178779),
        (-0.078411, 0.930809, 0.147602),
        (0.004733, 0.691367, 0.303900),
    ),
}


def linear(channels: Sequence[int]) -> RGB:
    """Turn sRGB channels from 0 to 255 into linear light."""
    red: float
    green: float
    blue: float
    red, green, blue = (
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in (channel / 255 for channel in channels)
    )
    return red, green, blue


def parse(colour: str) -> RGB:
    """Read a ``#rrggbb`` colour."""
    return linear([int(colour[i : i + 2], 16) for i in (1, 3, 5)])


def seen(colour: RGB, vision: str) -> RGB:
    """The colour as it looks with one of the `VISIONS`."""
    matrix: tuple[RGB, RGB, RGB] | None = VISIONS[vision]
    if matrix is None:
        return colour
    red: float
    green: float
    blue: float
    red, green, blue = (
        min(1.0, max(0.0, sum(a * b for a, b in zip(row, colour, strict=True))))
        for row in matrix
    )
    return red, green, blue


def contrast(colour1: RGB, colour2: RGB) -> float:
    """The WCAG contrast ratio of two colours, from 1 to 21."""
    dark: float
    light: float
    dark, light = sorted(
        0.2126 * red + 0.7152 * green + 0.0722 * blue
        for red, green, blue in (colour1, colour2)
    )
    return (light + 0.05) / (dark + 0.05)


def difference(colour1: RGB, colour2: RGB) -> float:
    """How different two colours look: their distance in the OKLab colour space."""

    def oklab(colour: RGB) -> RGB:
        long: float
        medium: float
        short: float
        long, medium, short = (
            sum(a * b for a, b in zip(row, colour, strict=True)) ** (1 / 3)
            for row in (
                (0.4122214708, 0.5363325363, 0.0514459929),
                (0.2119034982, 0.6806995451, 0.1073969566),
                (0.0883024619, 0.2817188376, 0.6299787005),
            )
        )
        return (
            0.2104542553 * long + 0.7936177850 * medium - 0.0040720468 * short,
            1.9779984951 * long - 2.4285922050 * medium + 0.4505937099 * short,
            0.0259040371 * long + 0.7827717662 * medium - 0.8086757660 * short,
        )

    return (
        sum((a - b) ** 2 for a, b in zip(oklab(colour1), oklab(colour2), strict=True)) ** 0.5
    )
