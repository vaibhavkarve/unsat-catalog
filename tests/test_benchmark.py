"""The estimator against exact counts, and a small run of the benchmark."""

import itertools as it
import json
import math
from pathlib import Path

import benchmark
import estimate
import pytest

ROOT: Path = Path(__file__).resolve().parents[1]


def every_irredundant(n: int) -> int:
    """Count the CNFs on ``n`` variables in which every clause is needed, one by one."""
    masks: list[int] = [c.false_under for c in estimate.candidates(n)]

    def count(start: int, own: list[int], covered: int) -> int:
        return sum(
            1 + count(i + 1, [o & ~mask for o in own] + [mask & ~covered], covered | mask)
            for i, mask in enumerate(masks[start:], start)
            if mask & ~covered and all(o & ~mask for o in own)
        )

    return count(0, [], 0)


def test_a_large_sample_counts_exactly() -> None:
    found: estimate.Unsat = estimate.minimal_unsat(3, 10**6, 0)
    assert found.count == 839  # The labeled minimally unsatisfiable CNFs on 3 variables.


def test_a_small_sample_is_close() -> None:
    counts: list[float] = [estimate.minimal_unsat(3, 100, s).count for s in range(20)]
    assert sum(counts) / len(counts) == pytest.approx(839, rel=0.15)
    irredundant: estimate.Irredundant = estimate.irredundant(3, 2000, 0)
    total: float = sum(count for count, _ in irredundant.levels)
    assert total == pytest.approx(every_irredundant(3), rel=0.1)


@pytest.mark.parametrize(
    ("value", "text"), [(1.23e13, "1.2 × 10<sup>13</sup>"), (9.99e5, "1 × 10<sup>6</sup>")]
)
def test_scientific(value: float, text: str) -> None:
    assert benchmark.scientific(value) == text


def test_units() -> None:
    assert [benchmark.amount(x) for x in (69, 6.7e6, 3e21)] == [
        "69 bytes",
        "6.7 MB",
        "3,000 EB",
    ]
    seconds: list[float] = [0.0014, 29.81, 3.5e11]
    assert [benchmark.duration(s) for s in seconds] == ["0.001 s", "29.8 s", "11,000 years"]


@pytest.mark.parametrize("known", [True, False])
def test_processor(known: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    info: Path = tmp_path / "cpuinfo"
    if known:
        info.write_text("flags: x\nmodel name\t: Some CPU\n")
    else:
        info.write_text("flags: x\n")
    monkeypatch.setattr(benchmark, "PROCESSOR", str(info))
    assert (benchmark.processor() == "Some CPU") is known


def test_processor_without_the_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(benchmark, "PROCESSOR", str(tmp_path / "nothing"))
    monkeypatch.setattr(benchmark.platform, "processor", lambda: "Another CPU")
    assert benchmark.processor() == "Another CPU"


def test_a_small_run(tmp_path: Path) -> None:
    results: Path = tmp_path / "results.json"
    tables: Path = tmp_path / "tables.md"
    arguments: list[str] = ["--max-n=3", "--target=3", "--samples=2000", "--seeds=2"]
    arguments += [f"--results={results}", f"--tables={tables}"]
    for _ in it.repeat(None, 2):  # The second run takes the place of the first.
        benchmark.main(arguments)
    runs: list[dict] = json.loads(results.read_text())
    assert len(runs) == 1
    run: dict = runs[0]
    assert [f["entries"] for f in run["files"]] == [1, 3, 39]
    # Estimating 3 variables from 3: the search and the entries are what was measured.
    assert run["estimate"]["entries"] == pytest.approx(839 / (8 * math.factorial(3)), rel=0.2)
    assert "## Estimate for 3 variables" in tables.read_text()


def test_the_tables_are_up_to_date() -> None:
    runs: list = json.loads((ROOT / "benchmarks" / "results.json").read_text())
    assert (ROOT / "docs" / "assets" / "benchmarks.md").read_text() == benchmark.tables(runs)
