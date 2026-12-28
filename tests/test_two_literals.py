import json
from collections import Counter
from pathlib import Path
from typing import Any

import count_two
import pytest
import two_literals
from normal_form.cnf import int_repr
from normal_form.isomorphism import enumerate_first_forms
from pysat.solvers import Minisat22

from unsat_catalog import canonical_form

DATA: Path = Path(__file__).resolve().parents[1] / "data"


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6])
def test_it_lists_what_normal_form_lists(n: int) -> None:
    found: list[tuple[Any, int]] = [
        (int_repr(first), automorphisms)
        for first, automorphisms in enumerate_first_forms(
            n, max_clause_size=2, minimally_unsat=True, progress=False
        )
    ]
    assert list(two_literals.classes(n).items()) == found


@pytest.mark.parametrize("n", [5, 6, 7, 8])
def test_the_files(n: int) -> None:
    text: str = (DATA / f"n{n}-max2lit.jsonl").read_text()
    entries: list[dict[str, Any]] = [json.loads(line) for line in text.splitlines()]
    assert Counter(entry["m"] for entry in entries) == count_two.count(n)
    forms: list[tuple[tuple[int, ...], ...]] = [
        tuple(map(tuple, entry["clauses"])) for entry in entries
    ]
    assert forms == sorted(set(forms), key=lambda form: (len(form), form))
    assert len({entry["id"] for entry in entries}) == len(entries)
    for entry, form in zip(entries, forms, strict=True):
        assert (entry["n"], entry["m"]) == (n, len(form))
        assert entry["id"].startswith(f"mu-{n}-{len(form)}-")
        assert entry["id"].endswith("-max2lit")
        assert max(map(len, form)) <= 2
        assert {abs(x) for clause in form for x in clause} == set(range(1, n + 1))
        with Minisat22(bootstrap_with=form) as solver:
            assert not solver.solve()
        for i in range(len(form)):
            with Minisat22(bootstrap_with=form[:i] + form[i + 1 :]) as solver:
                assert solver.solve()


def test_the_first_form_is_the_canonical_form() -> None:
    # `canonical_form` tries every renaming and flipping, up to 5 variables.
    for form, automorphisms in two_literals.classes(5).items():
        moved: tuple[tuple[int, ...], ...] = tuple(
            tuple((abs(x) % 5 + 1) * (-1 if x > 0 else 1) for x in clause) for clause in form
        )
        assert two_literals.first_form(moved, 5) == (form, automorphisms)
        assert canonical_form(moved) == form
