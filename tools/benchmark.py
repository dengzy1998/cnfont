"""Repeatable workload benchmark; run from any directory.

Timing: median of three unprofiled runs after a warmup. Profile and Python
allocation peak are separate runs. No wall-time assertions or network calls.
"""
import cProfile
import io
import json
import platform
import pstats
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def measure(name, size, operation):
    operation()
    samples = []
    for _ in range(3):
        start = time.perf_counter()
        result = operation()
        samples.append(time.perf_counter() - start)
    profile = cProfile.Profile()
    profile.runcall(operation)
    summary = io.StringIO()
    pstats.Stats(profile, stream=summary).strip_dirs().sort_stats("cumulative").print_stats(8)
    tracemalloc.start()
    operation()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {"workload": name, "size": size, "seconds": samples,
            "median_seconds": statistics.median(samples), "python_peak_bytes": peak,
            "result_size": len(result), "profile": summary.getvalue()}


from tempfile import TemporaryDirectory
from cnfont.charset import unique_characters, collect_files


def main():
    rows = []
    for count in (2000000, 4000000):
        source = ("中文字体ABC😀" * ((count + 7) // 8))[:count]
        rows.append(measure("charset deduplication", count, lambda: unique_characters(source)))
    with TemporaryDirectory(prefix=".cnfont-benchmark-", dir=Path(__file__).resolve().parents[1]) as tmp:
        path = Path(tmp) / "page.html"
        for count in (10000, 20000):
            path.write_text("<p>中文 &amp; ABC</p>" * count, encoding="utf-8")
            rows.append(measure("HTML collection", count, lambda: collect_files([path])))
        # Optional real font benchmark: pass a licensed local TTF/OTF/TTC path.
        if len(sys.argv) > 1:
            from cnfont.subsetter import subset_font
            for count in (100, 1000):
                chars = "".join(chr(0x4e00 + i) for i in range(count))
                def subset():
                    report = subset_font(sys.argv[1], chars, Path(tmp) / "out")
                    assert len(report.present) + len(report.missing) == count
                    return report.font_path.read_bytes()
                rows.append(measure("real font WOFF2 subset", count, subset))
    return rows


if __name__ == "__main__":
    print(json.dumps({"python": platform.python_version(), "results": main()}, indent=2))
