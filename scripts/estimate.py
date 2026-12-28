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
