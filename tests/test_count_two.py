import runpy
from pathlib import Path
from typing import Any

import count
import count_two
import pytest

ROOT: Path = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5])
def test_the_counts_agree_with_the_search(n: int) -> None:
    assert count_two.count(n) == count.count(n, 2)


def test_more_variables() -> None:
    # What normal-form's enumerate_first_forms finds with max_clause_size=2.
    assert [count_two.count(n).total() for n in (6, 7)] == [72, 165]


def test_the_table_is_up_to_date() -> None:
    generate: dict[str, Any] = runpy.run_path(
        str(ROOT / "docs" / "assets" / "figures" / "generate.py")
    )
    page: str = (ROOT / "docs" / "assets" / "mu-counts.md").read_text()
    table: str = generate["mu_counts"](ROOT / "benchmarks" / "short-clauses.json")
    assert page == table, "run `just figures`"
