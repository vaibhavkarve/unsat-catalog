"""Compare the data with published counts, and with the numbers on the results page."""

import json
import math
import re
import runpy
from collections import Counter
from collections.abc import Callable
from pathlib import Path

ROOT: Path = Path(__file__).resolve().parents[1]
RESULTS: str = (ROOT / "docs" / "results.md").read_text()
FIGURES: dict[str, object] = runpy.run_path(
    str(ROOT / "docs" / "assets" / "figures" / "generate.py")
)
SIZES: list[int] = [1, 2, 3, 4]
# Peitl and Szeider, "Finding the hardest formulas for resolution", JAIR 72 (2021), Table 3:
# saturated minimally unsatisfiable CNFs with every literal at least twice, up to 10 clauses.
PEITL_SZEIDER: dict[tuple[int, int], int] = {
    (2, 4): 1,
    (3, 5): 1,
    (3, 6): 3,
    (3, 7): 1,
    (3, 8): 1,
    (4, 6): 1,
    (4, 7): 14,
    (4, 8): 59,
    (4, 9): 87,
    (4, 10): 96,
}
# https://oeis.org/A018926, from n = 0.
A018926: list[int] = [1, 2, 8, 154, 89512]


def entries(n: int) -> list[dict]:
    lines: list[str] = (ROOT / "data" / f"n{n}.jsonl").read_text().splitlines()
    return [{**e, "clauses": tuple(map(tuple, e["clauses"]))} for e in map(json.loads, lines)]


def holds(name: str, entry: dict) -> bool:
    test: Callable[[object, int], bool] = FIGURES[name]  # ty: ignore[invalid-assignment]
    return test(entry["clauses"], entry["n"])


def test_saturated_counts_agree_with_peitl_and_szeider() -> None:
    found: Counter[tuple[int, int]] = Counter(
        (e["n"], e["m"])
        for n in SIZES
        for e in entries(n)
        if holds("is_regular", e) and holds("is_saturated", e)
    )
    assert {size: count for size, count in found.items() if size[1] <= 10} == PEITL_SZEIDER
    assert [found[4, m] for m in range(11, 17)] == [71, 45, 14, 5, 1, 1]
    for (n, m), count in PEITL_SZEIDER.items():
        assert f"| {n} | {m} | {count} | {count} |" in RESULTS


def test_disjoint_entries_give_a018926() -> None:
    labelled: dict[int, int] = {
        k: sum(
            2**k * math.factorial(k) // e["automorphisms"]
            for e in entries(k)
            if holds("is_disjoint", e)
        )
        for k in SIZES
    }
    assert [
        1 + sum(math.comb(n, k) * labelled[k] for k in range(1, n + 1)) for n in range(5)
    ] == A018926


def test_the_numbers_on_the_results_page() -> None:
    table: list[tuple[str, str, str, str]] = re.findall(
        r"^\| (\d) \| ([\d,]+) \| (\d+)(?: to (\d+))? \|$", RESULTS, re.M
    )
    assert len(table) == 4
    for n, count, low, high in table:
        sizes: list[int] = [e["m"] for e in entries(int(n))]
        assert int(count.replace(",", "")) == len(sizes)
        assert (int(low), int(high or low)) == (min(sizes), max(sizes))
    deficiency_one: list[int] = [sum(e["m"] == n + 1 for e in entries(n)) for n in SIZES]
    assert deficiency_one == [1, 2, 10, 86]
    assert "1, 2, 10 and 86" in RESULTS
