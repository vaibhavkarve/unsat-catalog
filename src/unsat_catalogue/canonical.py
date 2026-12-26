"""Pick one CNF from each class.

Two CNFs are in the same class if renaming and flipping variables turns one into the other.
To *flip* a variable is to swap it with its negation everywhere.

A CNF is written as a list of clauses, and a clause as a list of nonzero integers: ``3``
is variable 3, and ``-3`` is its negation. To sort a CNF, first sort the integers of each
clause. Then sort the clauses as lists. So ``[-2]`` comes before ``[-2, 1]``, which comes
before ``[-1]``.

Name the variables ``1`` to ``n``. Renaming and flipping them in every possible way gives
up to ``2**n * n!`` CNFs. Sort each one. The **canonical form** is the CNF that comes first.
This is simple enough to write in any language.
"""

import functools
import itertools as it
from collections.abc import Iterable, Iterator
from typing import NamedTuple, TypeAlias

Clauses: TypeAlias = tuple[tuple[int, ...], ...]

MAX_VARIABLES: int = 5
"""The most variables that `canonical_form` accepts. Each further one costs much more."""


class Canonical(NamedTuple):
    """The canonical form of a CNF, and its number of automorphisms.

    Attributes:
        clauses: the canonical form.
        automorphisms: how many ways of renaming and flipping variables give back
            the same CNF.
    """

    clauses: Clauses
    automorphisms: int


class _Table(NamedTuple):
    """Every clause on ``n`` variables, and where each renaming and flip sends it."""

    clauses: list[tuple[int, ...]]
    rank: dict[tuple[int, ...], int]
    moves: list[list[int]]


@functools.cache
def _table(n: int) -> _Table:
    """Number the clauses on the variables 1 to ``n`` in order, and list how they move."""
    clauses: list[tuple[int, ...]] = sorted(
        tuple(sorted(sign * var for var, sign in enumerate(signs, start=1) if sign))
        for signs in it.product((0, 1, -1), repeat=n)
        if any(signs)
    )
    rank: dict[tuple[int, ...], int] = {clause: i for i, clause in enumerate(clauses)}
    return _Table(clauses, rank, list(_moves(clauses, rank, n)))


def _moves(
    clauses: list[tuple[int, ...]], rank: dict[tuple[int, ...], int], n: int
) -> Iterator[list[int]]:
    """For each renaming and flip, the number that each clause moves to."""
    for names in it.permutations(range(1, n + 1)):
        for signs in it.product((1, -1), repeat=n):
            image: dict[int, int] = {}
            for var, (name, sign) in enumerate(zip(names, signs, strict=True), start=1):
                image[var] = name * sign
                image[-var] = -name * sign
            yield [rank[tuple(sorted(map(image.__getitem__, c)))] for c in clauses]


def renumber(clauses: Iterable[Iterable[int]]) -> Clauses:
    """Rename the variables of a CNF to 1, 2, ..., and put it in order.

    Repeated literals and repeated clauses are dropped.

    Raises:
        ValueError: if there is a 0, an empty clause, or a clause with a variable and its
            negation.
    """
    given: set[frozenset[int]] = set(map(frozenset, clauses))
    if any(not c or 0 in c or any(-literal in c for literal in c) for c in given):
        raise ValueError("Clauses must be nonempty, without 0 or a literal and its negation.")
    names: dict[int, int] = {
        old: new for new, old in enumerate(sorted({abs(x) for c in given for x in c}), start=1)
    }
    return tuple(
        sorted(tuple(sorted(names[abs(x)] * (1 if x > 0 else -1) for x in c)) for c in given)
    )


def canonicalise(clauses: Iterable[Iterable[int]]) -> Canonical:
    """Find the canonical form of a CNF, and count its symmetries.

    Raises:
        ValueError: if `renumber` rejects the clauses, or if they have more than
            `MAX_VARIABLES` variables.
    """
    numbered: Clauses = renumber(clauses)
    n: int = len({abs(x) for c in numbered for x in c})
    if n > MAX_VARIABLES:
        raise ValueError(f"At most {MAX_VARIABLES} variables are supported, not {n}.")
    table: _Table = _table(n)
    ranks: list[int] = [table.rank[c] for c in numbered]
    images: list[list[int]] = [sorted(map(move.__getitem__, ranks)) for move in table.moves]
    first: list[int] = min(images)
    # Each CNF of the class appears as often as the CNF has symmetries.
    return Canonical(tuple(map(table.clauses.__getitem__, first)), images.count(first))


def canonical_form(clauses: Iterable[Iterable[int]]) -> Clauses:
    """Find the canonical form of a CNF. See `canonicalise` for the errors."""
    return canonicalise(clauses).clauses
