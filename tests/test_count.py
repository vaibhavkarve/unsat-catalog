import json
import runpy
from collections import Counter
from pathlib import Path
from typing import Any

import count
import pytest

ROOT: Path = Path(__file__).resolve().parents[1]


def listed(n: int, k: int) -> Counter[int]:
    """The entries of the data with ``n`` variables and clauses of at most ``k`` literals."""
    lines: list[str] = (ROOT / "data" / f"n{n}.jsonl").read_text().splitlines()
    cnfs: list[list[list[int]]] = [json.loads(line)["clauses"] for line in lines]
    return Counter(len(cnf) for cnf in cnfs if max(map(len, cnf)) <= k)


@pytest.mark.parametrize(("n", "k"), [(1, 1), (2, 2), (3, 2), (3, 3), (4, 3), (4, 4)])
def test_the_counts_agree_with_the_data(n: int, k: int) -> None:
    assert count.count(n, k) == listed(n, k)


def test_the_saved_counts_agree_with_the_data() -> None:
    saved: dict[str, Any] = json.loads(count.RESULTS.read_text())
    assert saved["max_clause_size"] == count.MAX_SIZE
    for row in saved["rows"][:4]:
        by_clauses: Counter[int] = Counter({int(m): c for m, c in row["by_clauses"].items()})
        assert by_clauses == listed(row["n"], count.MAX_SIZE)


def test_write(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path: Path = tmp_path / "counts.json"
    count.write(path, largest=3)
    saved: dict[str, Any] = json.loads(count.RESULTS.read_text())
    assert json.loads(path.read_text())["rows"] == saved["rows"][:3]
    assert "3 variables: 39 in" in capsys.readouterr().out


def test_the_page_is_up_to_date() -> None:
    script: Path = ROOT / "docs" / "assets" / "figures" / "generate.py"
    generate: dict[str, Any] = runpy.run_path(str(script))
    page: str = (ROOT / "docs" / "assets" / "short-clauses.md").read_text()
    assert page == generate["short_clauses"](count.RESULTS), "run `just figures`"
