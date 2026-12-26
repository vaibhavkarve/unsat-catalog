"""Check every entry with MiniSat, through PySAT."""

import json
from pathlib import Path

import pytest
from pysat.solvers import Minisat22

DATA: Path = Path(__file__).resolve().parents[1] / "data"


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_minisat_agrees(n: int) -> None:
    for line in (DATA / f"n{n}.jsonl").read_text().splitlines():
        entry: dict = json.loads(line)
        # Each clause gets a selector variable, so that one solver can drop any clause.
        selectors: list[int] = list(range(n + 1, n + 1 + entry["m"]))
        with Minisat22(
            bootstrap_with=[
                [*clause, -s] for clause, s in zip(entry["clauses"], selectors, strict=True)
            ]
        ) as solver:
            assert not solver.solve(assumptions=selectors), entry["id"]
            for dropped in selectors:
                assert solver.solve(assumptions=[s for s in selectors if s != dropped]), entry[
                    "id"
                ]
