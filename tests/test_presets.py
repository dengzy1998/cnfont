"""Preset provenance, coverage and deterministic regeneration."""

import runpy
from pathlib import Path

import pytest

from cnfont.errors import CnfontError
from cnfont.presets import PRESET_NAMES, load_preset

ROOT = Path(__file__).resolve().parents[1]


def test_level_one_count():
    assert 3700 <= len(load_preset("gb2312-1")) <= 3800
    assert len(load_preset("gb2312-1")) == 3755


@pytest.mark.parametrize("name", ["gb2312-1", "gb2312-2"])
def test_hanzi_are_single_cjk_characters(name):
    characters = load_preset(name)
    assert all(len(char) == 1 and 0x4E00 <= ord(char) <= 0x9FFF for char in characters)


def test_level_two_is_superset():
    assert set(load_preset("gb2312-1")) < set(load_preset("gb2312-2"))
    assert len(load_preset("gb2312-2")) == 6763


def test_symbols_and_range_endpoints():
    symbols = set(load_preset("symbols"))
    assert set("、。，“”—…") <= symbols
    assert {chr(cp) for cp in range(0x3000, 0x3040)} <= symbols
    assert {chr(cp) for cp in range(0xFF00, 0xFF66)} <= symbols


@pytest.mark.parametrize("name", PRESET_NAMES)
def test_no_duplicate_characters_or_newlines(name):
    characters = load_preset(name)
    assert len(characters) == len(set(characters))
    assert "\n" not in characters


def test_unknown_preset_is_friendly():
    with pytest.raises(CnfontError, match="unknown preset"):
        load_preset("typo")


def test_generator_matches_all_committed_data():
    generator = runpy.run_path(str(ROOT / "tools" / "make_presets.py"))
    for name, characters in generator["generate_presets"]().items():
        expected = (characters + "\n").encode("utf-8")
        assert (ROOT / "src" / "cnfont" / "data" / f"{name}.txt").read_bytes() == expected


def test_generator_writes_deterministically(tmp_path):
    generator = runpy.run_path(str(ROOT / "tools" / "make_presets.py"))
    generator["main"].__globals__["DATA_DIR"] = tmp_path
    generator["main"]()
    before = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    generator["main"]()
    assert {path.name: path.read_bytes() for path in tmp_path.iterdir()} == before
