import itertools as it

import pytest
from hypothesis import given
from hypothesis import strategies as st

from unsat_catalogue.canonical import (
    Canonical,
    Clauses,
    canonical_form,
    canonicalise,
    renumber,
)

literals: st.SearchStrategy[int] = st.integers(1, 4).flatmap(
    lambda var: st.sampled_from([var, -var])
)
cnfs: st.SearchStrategy[list[list[int]]] = st.lists(
    st.lists(literals, min_size=1, max_size=4, unique_by=abs), min_size=1, max_size=6
)


def images(clauses: Clauses) -> list[Clauses]:
    """Every renaming and flipping, written out clause by clause."""
    names: list[int] = sorted({abs(x) for c in clauses for x in c})
    found: list[Clauses] = []
    for order in it.permutations(names):
        for signs in it.product((1, -1), repeat=len(names)):
            new: dict[int, int] = dict(zip(names, map(int.__mul__, order, signs), strict=True))
            moved: Clauses = tuple(
                sorted(
                    tuple(sorted(new[x] if x > 0 else -new[-x] for x in c)) for c in clauses
                )
            )
            found.append(moved)
    return found


@given(cnfs)
def test_the_canonical_form_is_the_first_of_the_class(cnf: list[list[int]]) -> None:
    numbered: Clauses = renumber(cnf)
    every: list[Clauses] = images(numbered)
    result: Canonical = canonicalise(cnf)
    assert result.clauses == min(every)
    assert result.automorphisms == every.count(numbered)


@given(cnfs, st.permutations([3, 5, 8, 13]), st.tuples(*[st.sampled_from([1, -1])] * 4))
def test_renaming_and_flipping_do_not_change_it(
    cnf: list[list[int]], names: list[int], signs: tuple[int, ...]
) -> None:
    moved: list[list[int]] = [
        [names[abs(x) - 1] * signs[abs(x) - 1] * (1 if x > 0 else -1) for x in c] for c in cnf
    ]
    assert canonical_form(moved) == canonical_form(cnf)


def test_repeats_are_dropped() -> None:
    assert renumber([[9, 9], [9], [-4]]) == ((-1,), (2,))


@pytest.mark.parametrize("cnf", [[[0]], [[]], [[1, -1]]])
def test_bad_clauses_are_refused(cnf: list[list[int]]) -> None:
    with pytest.raises(ValueError, match="nonempty"):
        canonicalise(cnf)


def test_too_many_variables_are_refused() -> None:
    with pytest.raises(ValueError, match="At most 5"):
        canonicalise([[1, 2, 3, 4, 5, 6]])
