"""Round-12 staged-publication metadata contracts."""

import os
import stat
from pathlib import Path

import pytest

from cnfont.subsetter import _publish_staged, subset_font

RWX_MODES = range(0o1000) if os.name == "posix" else (0o600, 0o640, 0o644, 0o700)


@pytest.mark.parametrize("existing", ("both", "font", "css"))
@pytest.mark.parametrize("mode", RWX_MODES, ids=lambda mode: f"mode-{mode:03o}")
def test_publication_preserves_every_existing_rwx_mode(tmp_path, existing, mode):
    output = tmp_path / "out"
    output.mkdir()
    font = output / "subset.ttf"
    css = output / "font.css"
    staged_font = tmp_path / "staged-font"
    staged_css = tmp_path / "staged-css"
    staged_font.write_bytes(b"new font")
    staged_css.write_bytes(b"new css")

    expected = {}
    if existing in ("both", "font"):
        font.write_bytes(b"old font")
        font.chmod(mode)
        expected[font] = mode
    if existing == "both":
        css_mode = mode ^ 0o777
        css.write_bytes(b"old css")
        css.chmod(css_mode)
        expected[css] = css_mode
    elif existing == "css":
        css.write_bytes(b"old css")
        css.chmod(mode)
        expected[css] = mode

    _publish_staged(((staged_font, font), (staged_css, css)))

    for path, expected_mode in expected.items():
        assert stat.S_IMODE(path.stat().st_mode) == expected_mode
        path.chmod(0o600)
    assert font.read_bytes() == b"new font"
    assert css.read_bytes() == b"new css"
    assert not staged_font.exists()
    assert not staged_css.exists()


@pytest.mark.parametrize("special", (0o1000, 0o2000, 0o4000))
def test_publication_drops_special_permission_bits(tmp_path, special):
    output = tmp_path / "out"
    output.mkdir()
    destination = output / "font.css"
    destination.write_bytes(b"old")
    destination.chmod(0o640 | special)
    staged = tmp_path / "staged-css"
    staged.write_bytes(b"new")

    _publish_staged(((staged, destination),))

    assert stat.S_IMODE(destination.stat().st_mode) == 0o640


@pytest.mark.parametrize("output_format", ("ttf", "woff", "woff2"))
def test_real_subset_replacement_preserves_both_output_modes(font_path, tmp_path, output_format):
    output = tmp_path / "out"
    report = subset_font(font_path, "中", output, output_format=output_format)
    report.font_path.chmod(0o640)
    report.css_path.chmod(0o604)

    replaced = subset_font(font_path, "国", output, output_format=output_format)

    assert stat.S_IMODE(replaced.font_path.stat().st_mode) == 0o640
    assert stat.S_IMODE(replaced.css_path.stat().st_mode) == 0o604


def test_publication_failure_restores_old_bytes_and_modes(tmp_path, monkeypatch):
    output = tmp_path / "out"
    output.mkdir()
    font = output / "subset.ttf"
    css = output / "font.css"
    font.write_bytes(b"old font")
    css.write_bytes(b"old css")
    font.chmod(0o640)
    css.chmod(0o604)
    staged_font = tmp_path / "staged-font"
    staged_css = tmp_path / "staged-css"
    staged_font.write_bytes(b"new font")
    staged_css.write_bytes(b"new css")
    replace = os.replace

    def fail_staged_css(source, destination):
        if Path(destination) == css and Path(source) == staged_css:
            raise OSError("simulated stylesheet publish failure")
        return replace(source, destination)

    monkeypatch.setattr("cnfont.subsetter.os.replace", fail_staged_css)
    with pytest.raises(OSError, match="simulated stylesheet"):
        _publish_staged(((staged_font, font), (staged_css, css)))

    assert font.read_bytes() == b"old font"
    assert css.read_bytes() == b"old css"
    assert stat.S_IMODE(font.stat().st_mode) == 0o640
    assert stat.S_IMODE(css.stat().st_mode) == 0o604
