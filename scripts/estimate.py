"""Estimate how many CNFs there are on too many variables to list, by random sampling.

The CNFs are grown one clause at a time, as a tree. Every CNF of the kind being counted
is at exactly one place in the tree. At each level of the tree, only a random sample of the
CNFs is kept, and each kept CNF stands for the ones that were dropped. This gives an
unbiased estimate (Rubinstein's *stochastic enumeration*). With a sample at least as large
as every level, the count is exact.

Counts are of *labeled* CNFs: two CNFs that differ by renaming or flipping variables both
count. Dividing by ``2**n * n!`` gives about the number of classes, because few large CNFs
have automorphisms.
"""

import itertools as it
import random
from typing import NamedTuple


class Candidate(NamedTuple):
    """A clause that a CNF on ``n`` variables can have."""

    literals: tuple[int, ...]
    false_under: int
    """The set of assignments that make the clause false, one bit for each."""
    variables: int
    """The set of its variables, one bit for each."""
    characters: int
    """The length of the clause in ``data/``, with its comma."""


class Unsat(NamedTuple):
    """An estimate of the minimally unsatisfiable CNFs that use all of ``n`` variables.

    Attributes:
        count: the number of labeled CNFs.
        clauses: their mean number of clauses.
        characters: the mean length of their clauses, written as in ``data/``.
    """

    count: float
    clauses: float
    characters: float


class Irredundant(NamedTuple):
    """An estimate of the CNFs in which every clause has an assignment of its own.

    These are what the search for minimally unsatisfiable CNFs grows.

    Attributes:
        levels: for each number of clauses, the number of labeled CNFs with it, and a
            few of them.
    """

    levels: list[tuple[float, list[tuple[tuple[int, ...], ...]]]]


def candidates(n: int) -> list[Candidate]:
    """List every clause on the variables 1 to ``n`` that isn't a tautology."""
    found: list[Candidate] = []
    for signs in it.product((0, 1, -1), repeat=n):
        literals: tuple[int, ...] = tuple(
            sorted(sign * var for var, sign in enumerate(signs, start=1) if sign)
        )
        if not literals:
            continue
        false_under: int = sum(
            1 << point
            for point in range(2**n)
            if all((point >> (abs(x) - 1) & 1) == (x < 0) for x in literals)
        )
        variables: int = sum(1 << (abs(x) - 1) for x in literals)
        characters: int = len(",".join(map(str, literals))) + 3  # "[", "]" and ",".
        found.append(Candidate(literals, false_under, variables, characters))
    return found


def minimal_unsat(n: int, size: int, seed: int) -> Unsat:
    """Estimate the minimally unsatisfiable CNFs on ``n`` variables.

    A CNF is one when its clauses cover every assignment, and each clause covers one that
    no other does. The tree always adds a clause that is false under the first assignment
    not yet covered. Later branches leave out the clauses of earlier ones, so that no CNF
    appears twice.

    Args:
        n: the number of variables.
        size: the most CNFs to keep at each level.
        seed: for the random numbers.
    """
    rng: random.Random = random.Random(seed)
    every: int = (1 << (1 << n)) - 1
    everything: int = (1 << n) - 1
    by_point: list[list[tuple[int, Candidate]]] = [
        [(i, c) for i, c in enumerate(candidates(n)) if c.false_under >> point & 1]
        for point in range(2**n)
    ]
    # Covered assignments, each clause's own ones, left out clauses, variables, length.
    level: list[tuple[int, tuple[int, ...], int, int, int]] = [(0, (), 0, 0, 0)]
    weight: float = 1.0
    count: float = 0.0
    clauses: float = 0.0
    characters: float = 0.0
    depth: int = 0
    while level:
        depth += 1
        children: list[tuple[int, tuple[int, ...], int, int, int]] = []
        for covered, own, left_out, variables, length in level:
            point: int = (~covered & (covered + 1)).bit_length() - 1
            for index, new in by_point[point]:
                if left_out >> index & 1:
                    continue
                left_out |= 1 << index
                mask: int = new.false_under
                for mine in own:
                    if not mine & ~mask:
                        break  # This clause would have no assignment of its own.
                else:
                    total: int = length + new.characters
                    if covered | mask != every:
                        children.append(
                            (
                                covered | mask,
                                (*(mine & ~mask for mine in own), mask & ~covered),
                                left_out,
                                variables | new.variables,
                                total,
                            )
                        )
                    elif variables | new.variables == everything:
                        count += weight
                        clauses += weight * depth
                        characters += weight * (total + 1)  # Two brackets, one less comma.
        if len(children) > size:
            weight *= len(children) / size
            children = rng.sample(children, size)
        level = children
    return Unsat(count, clauses / count, characters / count)


def irredundant(n: int, size: int, seed: int, kept: int = 40) -> Irredundant:
    """Estimate the CNFs on ``n`` variables in which every clause is needed.

    Removing a clause from such a CNF leaves another one, so every CNF with ``m`` clauses
    can be built in ``m!`` orders. ``size`` random CNFs are grown together. At each number
    of clauses, a CNF is picked in proportion to the number of clauses that it can take,
    and gets one of them (a *particle filter*). The estimate is unbiased, and its spread is
    much smaller than with the tree of `minimal_unsat`, which is very uneven here.

    Args:
        n: the number of variables.
        size: the number of CNFs grown together.
        seed: for the random numbers.
        kept: how many CNFs of each number of clauses to return.
    """
    rng: random.Random = random.Random(seed)
    every: list[Candidate] = candidates(n)
    # Covered assignments, each clause's own ones, the clauses.
    level: list[tuple[int, tuple[int, ...], tuple[int, ...]]] = [(0, (), ())] * size
    count: float = 1.0
    levels: list[tuple[float, list[tuple[tuple[int, ...], ...]]]] = []
    clauses: int = 0
    while True:
        clauses += 1
        allowed: list[list[int]] = [
            [
                index
                for index, clause in enumerate(every)
                if clause.false_under & ~covered
                and all(mine & ~clause.false_under for mine in own)
            ]
            for covered, own, _ in level
        ]
        total: int = sum(map(len, allowed))
        if not total:
            return Irredundant(levels)
        count *= total / size / clauses
        grown: list[tuple[int, tuple[int, ...], tuple[int, ...]]] = []
        for parent in rng.choices(range(size), weights=list(map(len, allowed)), k=size):
            covered: int
            own: tuple[int, ...]
            chosen: tuple[int, ...]
            covered, own, chosen = level[parent]
            index: int = rng.choice(allowed[parent])
            mask: int = every[index].false_under
            grown.append(
                (
                    covered | mask,
                    (*(mine & ~mask for mine in own), mask & ~covered),
                    (*chosen, index),
                )
            )
        level = grown
        examples: list[tuple[tuple[int, ...], ...]] = [
            tuple(every[i].literals for i in item[2])
            for item in rng.sample(level, min(kept, size))
        ]
        levels.append((count, examples))
