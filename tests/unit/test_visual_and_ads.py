"""Screenshot comparison and ad-request matching — no browser, no network."""

from __future__ import annotations

import io

import pytest
from PIL import Image, ImageDraw

from shopsmart import visual
from shopsmart.ads import is_ad_request


def png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def canvas(size=(200, 100), colour="white") -> Image.Image:
    return Image.new("RGB", size, colour)


# ── comparison ────────────────────────────────────────────────────────
def test_identical_images_have_no_differing_pixels():
    result = visual.compare(canvas(), canvas())
    assert result.differing_pixels == 0
    assert result.passes()


def test_noise_below_the_channel_threshold_is_ignored():
    """Anti-aliasing jitter must not fail a run."""
    nudged = canvas(colour=(255 - visual.CHANNEL_THRESHOLD, 255, 255))
    assert visual.compare(canvas(), nudged).differing_pixels == 0


def test_a_glyph_sized_change_fails_the_comparison():
    """A 4x4 block is far smaller than one changed digit, and still fails."""
    changed = canvas()
    ImageDraw.Draw(changed).rectangle([10, 10, 13, 13], fill="black")
    result = visual.compare(canvas(), changed)
    assert result.differing_pixels == 16
    assert not result.passes()


def test_a_size_change_always_fails():
    result = visual.compare(canvas((200, 100)), canvas((200, 101)))
    assert not result.same_size
    assert result.ratio == 1.0
    assert not result.passes()


# ── the snapshot assertion ────────────────────────────────────────────
def snapshot(tmp_path, image, **kwargs):
    return visual.assert_matches_snapshot(
        png(image),
        "example",
        platform="testos",
        output_dir=tmp_path / "out",
        snapshot_dir=tmp_path / "snapshots",
        **kwargs,
    )


def test_a_missing_baseline_fails_and_leaves_the_candidate(tmp_path):
    """A test must never pass by writing its own baseline."""
    with pytest.raises(AssertionError, match="No baseline example-chromium-testos.png"):
        snapshot(tmp_path, canvas())
    assert (tmp_path / "out" / "example-chromium-actual.png").exists()
    assert not (tmp_path / "snapshots").exists()


def test_update_writes_the_baseline_and_a_rerun_then_matches(tmp_path):
    snapshot(tmp_path, canvas(), update=True)
    assert (tmp_path / "snapshots" / "example-chromium-testos.png").exists()
    snapshot(tmp_path, canvas())


def test_a_mismatch_fails_and_leaves_actual_and_diff(tmp_path):
    snapshot(tmp_path, canvas(), update=True)
    changed = canvas()
    ImageDraw.Draw(changed).rectangle([0, 0, 49, 49], fill="black")
    with pytest.raises(AssertionError, match="2500 pixels differ"):
        snapshot(tmp_path, changed)
    assert (tmp_path / "out" / "example-chromium-actual.png").exists()
    assert (tmp_path / "out" / "example-chromium-diff.png").exists()


def test_baselines_are_named_per_platform():
    assert visual.baseline_path("grid", platform="linux").name == "grid-chromium-linux.png"


@pytest.mark.parametrize("browser", ["chromium", "firefox", "webkit"])
def test_baselines_are_named_per_browser(browser):
    """Each engine renders fonts differently, so each has its own baseline."""
    path = visual.baseline_path("grid", platform="linux", browser=browser)
    assert path.name == f"grid-{browser}-linux.png"


def test_a_baseline_for_one_browser_does_not_satisfy_another(tmp_path):
    """A Chromium baseline must never be compared against a Firefox render."""
    snapshot(tmp_path, canvas(), update=True)
    with pytest.raises(AssertionError, match="No baseline example-firefox-testos.png"):
        snapshot(tmp_path, canvas(), browser="firefox")


def test_the_committed_baseline_is_a_readable_png():
    """Guard the guard: a corrupt or empty baseline would fail every live run."""
    committed = sorted(visual.SNAPSHOT_DIR.glob("*-*-*.png"))
    assert committed, "no visual baseline is committed"
    for path in committed:
        with Image.open(path) as image:
            assert image.format == "PNG"
            assert image.width > 0 and image.height > 0


# ── ad blocking ───────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "url",
    [
        "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js",
        "https://googleads.g.doubleclick.net/pagead/ads?client=ca-pub-1",
        "https://www.googleadservices.com/pagead/conversion.js",
        "https://ep1.adtrafficquality.google/getconfig/sodar",
        "https://fundingchoicesmessages.google.com/i/pub-1",
    ],
)
def test_ad_network_requests_are_blocked(url):
    assert is_ad_request(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.automationexercise.com/products",
        "https://www.automationexercise.com/static/doubleclick.net.js",
        "https://fonts.googleapis.com/css?family=Google%20Sans",
        "https://fonts.gstatic.com/s/googlesans/v1/font.woff2",
        "https://notdoubleclick.net/",
    ],
)
def test_first_party_and_font_requests_are_not_blocked(url):
    """Matched on the host, so a first-party path containing an ad host is safe."""
    assert not is_ad_request(url)
