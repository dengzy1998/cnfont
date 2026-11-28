"""Round-7 generated Unicode, HTML and output-name invariants."""

import random
from unicodedata import category

import pytest

from cnfont.charset import strip_html, unique_characters
from cnfont.errors import CnfontError
from cnfont.subsetter import _output_stem, make_css


CHAR_ALPHABET = "abc中日かな한😀𠀀\t\n\x00\x1f\u0301\u200d\ud800\udfff"


@pytest.mark.parametrize("seed", range(120))
def test_generated_chunked_character_sets_match_first_seen_contract(seed):
    rng = random.Random(seed + 0x7300)
    chunks = ["".join(rng.choice(CHAR_ALPHABET) for _ in range(rng.randrange(0, 40)))
              for _ in range(rng.randrange(1, 20))]
    expected = "".join(dict.fromkeys(
        char for chunk in chunks for char in chunk
        if category(char) not in {"Cc", "Cs"}
    ))
    assert unique_characters(chunks) == expected


@pytest.mark.parametrize("seed", range(80))
def test_generated_html_text_extraction_ignores_markup_and_comments(seed):
    rng = random.Random(seed + 0x7400)
    first = "".join(rng.choice("A中😀") for _ in range(1 + seed % 8))
    second = "".join(rng.choice("B日🙂") for _ in range(1 + seed % 7))
    fragment = f"<article data-x='{seed}'><!--hidden {first}--><p>{first}&amp;&#x4e2d;<b>{second}</b></p></article>"
    extracted = strip_html(fragment)
    assert "hidden" not in extracted
    assert "<" not in extracted and ">" not in extracted
    assert "&中" in extracted
    assert first in extracted and second in extracted


@pytest.mark.parametrize("seed", range(50))
def test_css_family_and_filename_escaping_stays_inside_quoted_tokens(seed):
    family = f'家族 "{seed}\\line\n<'
    filename = f"font #{seed}.woff2"
    css = make_css(family, filename, "woff2")
    assert 'font-family: "' in css
    assert '\\"' in css and "\\\\" in css and "\\a " in css and "\\3c " in css
    assert f"font%20%23{seed}.woff2" in css
    assert css.endswith('font-display: swap;\n}\n')


@pytest.mark.parametrize("stem", ["", ".", "..", "CON", "nul.txt", "AUX", "LPT9", "CONIN$", "conout$.woff2", "COM¹", "LPT³", "name.", "name ", "a/b", "a\\b", "bad:name", "bad?name", "x\x00y", "x\ud800y"])
def test_output_stem_rejects_path_control_and_reserved_names(stem):
    with pytest.raises(CnfontError):
        _output_stem(stem)


@pytest.mark.parametrize("stem", ["brand-font", "中文字体", "font.v2", "space name", "COM0", "LPT10"])
def test_output_stem_accepts_safe_unicode_and_nonreserved_names(stem):
    assert _output_stem(stem) == stem

