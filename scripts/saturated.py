"""Whether a minimally unsatisfiable CNF is saturated.

It is saturated if adding any literal to any clause makes it satisfiable. The literal is on
a variable that the clause doesn't have yet.

Take a clause of a minimally unsatisfiable CNF, and the assignments that make only this
clause false. Adding a literal to the clause makes the CNF satisfiable exactly if the
literal is true under one of them. So the CNF is saturated exactly if, for each clause and
each variable that the clause lacks, the variable takes both values among them.
"""

from collections.abc import Sequence
from functools import cache


@cache
def _true(n: int) -> tuple[int, ...]:
    """For each variable, the set of assignments that make it true, one bit for each."""
    return tuple(sum(1 << x for x in range(2**n) if x >> v & 1) for v in range(n))


@cache
def _against(clause: tuple[int, ...], n: int) -> int:
    """The set of assignments that make a clause false."""
    found: int = (1 << 2**n) - 1
    for literal in clause:
        true: int = _true(n)[abs(literal) - 1]
        found &= ~true if literal > 0 else true
    return found


def is_saturated(clauses: Sequence[tuple[int, ...]], n: int) -> bool:
    """Whether a minimally unsatisfiable CNF is saturated.

    Args:
        clauses: the clauses of a minimally unsatisfiable CNF on the variables 1 to ``n``.
        n: the number of variables.
    """
    masks: list[int] = [_against(clause, n) for clause in clauses]
    seen: int = 0
    twice: int = 0
    for mask in masks:
        twice |= seen & mask
        seen |= mask
    for clause, mask in zip(clauses, masks, strict=True):
        only: int = mask & ~twice
        present: set[int] = {abs(literal) for literal in clause}
        for variable, true in enumerate(_true(n), start=1):
            if variable not in present and not (only & true and only & ~true):
                return False
    return True
