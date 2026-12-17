"""Screenshot comparison against committed baselines.

Playwright's ``expect(page).to_have_screenshot()`` exists only in the Node.js
test runner; the Python package has no equivalent. This module is the small
part of it the suite needs: compare a PNG to a committed baseline with a
tolerance, and on failure leave the actual image and a diff behind for a
person to look at.

Baselines are per browser and per platform, named
``<name>-<browser>-<platform>.png``, because font rasterisation differs
between macOS and Linux, and between Chromium, Firefox and WebKit; a shared
baseline would need a tolerance loose enough to miss a real change. Same
reasoning, and same naming scheme, as the Node runner.

When a baseline is missing, the test fails — it never passes by writing one.
The candidate image is saved under ``recordings/visual/``; a person reviews it
and commits it, or reruns with ``UPDATE_SNAPSHOTS=1`` to write it in place.
"""

from __future__ import annotations

import io
import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops

REPO_ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT_DIR = REPO_ROOT / "tests" / "ui" / "snapshots"
OUTPUT_DIR = REPO_ROOT / "recordings" / "visual"

#: A pixel "differs" when any colour channel moves by more than this (0-255).
#: Absorbs anti-aliasing noise; a glyph or colour change is far above it.
CHANNEL_THRESHOLD = 16

#: Fraction of pixels allowed to differ. Deliberately tight: repeated renders
#: on one machine were byte-identical, so the tolerance only has to absorb
#: noise. Measured: changing one digit of one price in the baseline region
#: moves 89 pixels, about 0.02% — twice this threshold.
MAX_DIFF_RATIO = 0.0001


@dataclass(frozen=True)
class Comparison:
    size_expected: tuple[int, int]
    size_actual: tuple[int, int]
    differing_pixels: int

    @property
    def same_size(self) -> bool:
        return self.size_expected == self.size_actual

    @property
    def ratio(self) -> float:
        if not self.same_size:
            return 1.0
        width, height = self.size_expected
        return self.differing_pixels / (width * height)

    def passes(self, max_ratio: float = MAX_DIFF_RATIO) -> bool:
        return self.same_size and self.ratio <= max_ratio


def _difference_mask(expected: Image.Image, actual: Image.Image, threshold: int):
    """A 1-bit-style mask: 255 where any channel moved by more than ``threshold``."""
    red, green, blue = ImageChops.difference(expected, actual).split()
    largest = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    return largest.point(lambda value: 255 if value > threshold else 0)


def compare(
    expected: Image.Image, actual: Image.Image, threshold: int = CHANNEL_THRESHOLD
) -> Comparison:
    """Count the pixels that differ between two images."""
    expected, actual = expected.convert("RGB"), actual.convert("RGB")
    if expected.size != actual.size:
        return Comparison(expected.size, actual.size, differing_pixels=-1)
    mask = _difference_mask(expected, actual, threshold)
    return Comparison(expected.size, actual.size, mask.histogram()[255])


def diff_image(
    expected: Image.Image, actual: Image.Image, threshold: int = CHANNEL_THRESHOLD
) -> Image.Image:
    """The actual image, faded, with every differing pixel painted red."""
    expected, actual = expected.convert("RGB"), actual.convert("RGB")
    faded = Image.blend(actual, Image.new("RGB", actual.size, "white"), 0.7)
    red = Image.new("RGB", actual.size, (255, 0, 0))
    return Image.composite(red, faded, _difference_mask(expected, actual, threshold))


def baseline_path(
    name: str, platform: str = sys.platform, browser: str = "chromium"
) -> Path:
    return SNAPSHOT_DIR / f"{name}-{browser}-{platform}.png"


def assert_matches_snapshot(
    png: bytes,
    name: str,
    *,
    update: bool = False,
    max_ratio: float = MAX_DIFF_RATIO,
    platform: str = sys.platform,
    browser: str = "chromium",
    output_dir: Path = OUTPUT_DIR,
    snapshot_dir: Path = SNAPSHOT_DIR,
) -> None:
    """Fail unless ``png`` matches the committed baseline called ``name``."""
    baseline = snapshot_dir / baseline_path(name, platform, browser).name
    actual = Image.open(io.BytesIO(png))

    if update:
        baseline.parent.mkdir(parents=True, exist_ok=True)
        baseline.write_bytes(png)
        print(f"UPDATE_SNAPSHOTS: wrote baseline {baseline.name}")
        return

    output_dir.mkdir(parents=True, exist_ok=True)
    actual_path = output_dir / f"{name}-{browser}-actual.png"

    if not baseline.exists():
        actual_path.write_bytes(png)
        raise AssertionError(
            f"No baseline {baseline.name} for {browser} on {platform!r}. The candidate "
            f"was saved to {actual_path.name} in {output_dir.name}/ — review it, then "
            f"commit it to tests/ui/snapshots/ or rerun with UPDATE_SNAPSHOTS=1."
        )

    expected = Image.open(baseline)
    result = compare(expected, actual)
    if result.passes(max_ratio):
        return

    actual_path.write_bytes(png)
    if result.same_size:
        diff_path = output_dir / f"{name}-{browser}-diff.png"
        diff_image(expected, actual).save(diff_path)
        detail = (
            f"{result.differing_pixels} pixels differ ({result.ratio:.4%}, allowed "
            f"{max_ratio:.4%}). Diff saved to {diff_path.name}."
        )
    else:
        detail = f"size changed from {result.size_expected} to {result.size_actual}."
    raise AssertionError(f"{name} no longer matches {baseline.name}: {detail}")
