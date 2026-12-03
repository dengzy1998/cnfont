"""Round 18: source budgets, publication faults and real CLI pipelines."""
import os
import random

import pytest
from fontTools.ttLib import TTFont

from cnfont.charset import collect_files
from cnfont.cli import main
from cnfont.errors import CnfontError
from cnfont.subsetter import _publish_staged, subset_font


@pytest.mark.parametrize("seed", range(1500))
def test_collection_aggregate_budget_charges_decoded_bytes_before_html_stripping(seed, tmp_path, monkeypatch):
    import cnfont.charset as module
    rng = random.Random(0x180101 + seed)
    texts = ["<p>" + "".join(rng.choice("中文测ABC") for _ in range(1 + rng.randrange(30))) + "</p>" for _ in range(3)]
    encoding = "gb18030" if seed & 1 else "utf-8"
    for i, text in enumerate(texts):
        (tmp_path / f"{i}.html").write_bytes(text.encode(encoding))
    size = sum(len(text.encode("utf-8")) for text in texts)
    monkeypatch.setattr(module, "MAX_TOTAL_BYTES", size)
    expected = "".join(dict.fromkeys("".join(text[3:-4] for text in texts)))
    assert collect_files([tmp_path]) == expected
    monkeypatch.setattr(module, "MAX_TOTAL_BYTES", size - 1)
    with pytest.raises(CnfontError, match="size limit"):
        collect_files([tmp_path])


@pytest.mark.parametrize("seed", range(1200))
def test_traversal_budgets_charge_ignored_entries_and_depth(seed, tmp_path, monkeypatch):
    import cnfont.charset as module
    count = 1 + seed % 19
    for i in range(count):
        (tmp_path / f"{i}.bin").write_bytes(b"ignored")
    monkeypatch.setattr(module, "MAX_SOURCE_FILES", count)
    assert collect_files([tmp_path]) == ""
    monkeypatch.setattr(module, "MAX_SOURCE_FILES", count - 1)
    with pytest.raises(CnfontError, match="count exceeds"):
        collect_files([tmp_path])
    monkeypatch.setattr(module, "MAX_SOURCE_FILES", 10000)
    depth = 1 + seed % 8
    current = tmp_path
    for i in range(depth):
        current = current / str(i)
        current.mkdir()
    (current / "text.txt").write_text("中A", encoding="utf-8")
    monkeypatch.setattr(module, "MAX_SOURCE_DEPTH", depth)
    assert collect_files([tmp_path]) == "中A"
    monkeypatch.setattr(module, "MAX_SOURCE_DEPTH", depth - 1)
    with pytest.raises(CnfontError, match="depth exceeds"):
        collect_files([tmp_path])


@pytest.mark.parametrize("seed", range(1200))
def test_publication_preparation_and_replacement_faults_preserve_both_outputs(seed, tmp_path, monkeypatch):
    import cnfont.subsetter as module
    real_chmod = os.chmod
    staging = tmp_path / "staging"
    staging.mkdir()
    outputs = []
    originals = {}
    for i, name in enumerate(("font.woff2", "font.css")):
        staged, final = staging / name, tmp_path / name
        staged.write_bytes(f"new-{seed}-{i}".encode())
        if seed & (1 << i):
            value = f"old-{seed}-{i}".encode()
            final.write_bytes(value)
            final.chmod((seed * 13 + i) % 512)
            originals[final] = (value, final.stat().st_mode & 0o777)
        outputs.append((staged, final))
    operation = ("replace", "link", "chmod")[seed % 3]
    # Preparation failures require at least one existing destination.
    if operation != "replace" and not originals:
        final = outputs[0][1]
        final.write_bytes(b"old")
        originals[final] = (b"old", final.stat().st_mode & 0o777)
    real = getattr(module.os, operation)
    calls = []
    fail_at = 1 + seed % 2 if operation == "replace" else 1
    def injected(*args, **kwargs):
        calls.append(args)
        if len(calls) == fail_at:
            raise OSError("injected publication fault")
        return real(*args, **kwargs)
    monkeypatch.setattr(module.os, operation, injected)
    with pytest.raises(OSError, match="injected"):
        _publish_staged(outputs)
    for _, final in outputs:
        assert final.exists() == (final in originals)
        if final in originals:
            assert final.stat().st_mode & 0o777 == originals[final][1]
            real_chmod(final, 0o600)
            assert final.read_bytes() == originals[final][0]


@pytest.mark.parametrize("seed", range(1500))
def test_missing_glyph_gate_closes_loaded_font_and_preserves_outputs(seed, font_path, tmp_path, monkeypatch):
    import cnfont.subsetter as module
    from cnfont.subsetter import load_font
    requested = "中A" + chr(0x20000 + seed)
    out = tmp_path / "out"
    out.mkdir()
    before = {}
    for name in ("fixture-subset.woff2", "font.css"):
        path = out / name
        path.write_bytes(f"prior-{seed}-{name}".encode())
        before[name] = path.read_bytes()
    font = load_font(font_path)
    closes = []
    real_close = font.close
    def close():
        closes.append(True)
        real_close()
    monkeypatch.setattr(font, "close", close)
    monkeypatch.setattr(module, "load_font", lambda *args: font)
    with pytest.raises(CnfontError, match="missing 1 requested"):
        subset_font(font_path, requested, out, fail_on_missing=True)
    assert closes == [True]
    assert {p.name: p.read_bytes() for p in out.iterdir()} == before


@pytest.mark.parametrize("seed", range(900))
def test_cli_combines_repeated_sources_and_reopens_the_actual_subset(seed, font_path, tmp_path, capsys):
    rng = random.Random(0x180105 + seed)
    literal = "".join(rng.choice("ABC中国文字") for _ in range(1 + seed % 40))
    page = tmp_path / "page.html"
    page.write_text('<p title="忽略">网站&#xFF0C;</p><!--略-->', encoding="utf-8")
    note = tmp_path / "note.md"
    note.write_text("文字\nA", encoding="utf-8")
    fmt = ("ttf", "woff", "woff2")[seed % 3]
    out = tmp_path / "out"
    args = ["subset", str(font_path), "--text", literal[:len(literal)//2], "--text", literal[len(literal)//2:],
            "--from", str(page), "--from", str(note), "--format", fmt,
            "--output-name", f"子集-{seed}", "--css-name", f"Family {seed}", "-o", str(out)]
    assert main(args) == 0
    expected = set(literal + "网站，文字A")
    with TTFont(out / f"子集-{seed}.{fmt}") as font:
        assert set(font.getBestCmap()) == {ord(c) for c in expected}
    css = (out / "font.css").read_text(encoding="utf-8")
    assert f'font-family: "Family {seed}";' in css
    captured = capsys.readouterr()
    assert f"Requested chars: {len(expected)}; present: {len(expected)}; missing: 0" in captured.out
    assert not captured.err
    assert sorted(p.suffix for p in out.iterdir()) == sorted([".css", "." + fmt])
