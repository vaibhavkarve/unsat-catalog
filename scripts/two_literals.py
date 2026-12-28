"""List the entries whose clauses have at most 2 literals.

normal-form can list these too, but its time grows too fast: 8 variables is out of reach.
CNFs with at most 2 literals in each clause have a structure that gives a much faster way.

A variable is *singular* if it, or its negation, is in only one clause. Removing a singular
variable ``v`` by resolution (the clauses with ``v`` and ``-v`` are combined in pairs)
gives a minimally unsatisfiable CNF again, with one variable and one clause less. The only
minimally unsatisfiable CNFs on ``n`` variables with no singular variable are the renamings
and flippings of one CNF ``B(n)``: ``1 ↔ 2 ↔ … ↔ n ↔ -1``. See H. Abbasizanjani and
O. Kullmann, *The classification of minimally unsatisfiable 2-CNFs*, arXiv:2003.03639.

So the CNFs on ``n`` variables are ``B(n)``, and the ones that come from undoing such a
resolution in a CNF on ``n - 1`` variables. `classes` builds them that way. The tests check
that each CNF it builds for up to 8 variables is minimally unsatisfiable.
"""

from collections.abc import Iterator
from functools import cache
from itertools import combinations
from typing import TypeAlias

from unsat_catalog.canonical import Clauses


def first_form(clauses: Clauses, n: int) -> tuple[Clauses, int]:
    """The canonical form of a CNF, and its number of automorphisms.

    This gives what `unsat_catalog.canonical_form` gives, but doesn't try every renaming
    and flipping. It chooses the literal that becomes ``-n``, then the one that becomes
    ``-(n - 1)``, and so on. It stops as soon as the CNF can't come first any more.

    Args:
        clauses: clauses of 1 or 2 literals, on the variables 1 to ``n``.
        n: the number of variables.
    """
    image: dict[int, int] = {}
    best: list[tuple[int, ...]] = []
    times: int = 0
    # A CNF comes first when its first clause is a single literal, or else when many
    # clauses have -n. Trying those literals early finds a good CNF early.
    literals: list[int] = sorted(
        (sign * var for var in range(1, n + 1) for sign in (1, -1)),
        key=lambda x: (-((x,) in clauses), -sum(x in clause for clause in clauses)),
    )

    def least(name: int) -> list[tuple[int, ...]]:
        # A CNF that comes before every CNF that the names chosen so far can lead to. No
        # unnamed literal can become anything before -name, and two can't both become it.
        found: list[tuple[int, ...]] = []
        for clause in clauses:
            known: list[int] = [image[x] for x in clause if x in image]
            free: range = range(-name, -name + len(clause) - len(known))
            found.append(tuple(sorted((*known, *free))))
        found.sort()
        return found

    def choose(name: int) -> None:
        nonlocal best, times
        bound: list[tuple[int, ...]] = least(name)
        if times and bound > best:
            return
        if not name:
            times = times + 1 if times and bound == best else 1
            best = bound
            return
        for literal in literals:
            if literal not in image:
                image[literal], image[-literal] = -name, name
                choose(name - 1)
                del image[literal], image[-literal]

    choose(n)
    return tuple(best), times


def extensions(clauses: Clauses, n: int) -> Iterator[Clauses]:
    """Undo a resolution on a new variable ``n`` in every way.

    Choose a literal ``a``, or nothing, and some of the clauses that have ``a``. Add the
    clause ``a ∨ n``, and in each chosen clause put ``-n`` in the place of ``a``. The
    chosen clause ``a`` can also come from ``a ∨ -n``. With nothing for ``a``, the new
    clause is ``n``, and the chosen clauses of 1 literal get ``-n`` added. The other sign
    of ``n`` gives the same classes.
    """
    literals: list[int] = [sign * var for var in range(1, n) for sign in (1, -1)]
    for a in [None, *literals]:
        # The clauses of the CNF that the resolution could have made, each with the
        # clause with -n that it could have come from.
        sides: list[tuple[tuple[int, ...], tuple[int, ...]]] = []
        for clause in clauses:
            if a is None:
                if len(clause) == 1:
                    sides.append((clause, (*clause, -n)))
            elif a in clause:
                sides.append((clause, (*(x for x in clause if x != a), -n)))
                if len(clause) == 1:
                    sides.append((clause, (a, -n)))
        main: tuple[int, ...] = (n,) if a is None else (a, n)
        for size in range(1, len(sides) + 1):
            for chosen in combinations(sides, size):
                gone: set[tuple[int, ...]] = {old for old, _ in chosen}
                if len(gone) == size:
                    kept: list[tuple[int, ...]] = [c for c in clauses if c not in gone]
                    yield (*kept, main, *(new for _, new in chosen))


def cycle(n: int) -> Clauses:
    """The CNF ``B(n)``: ``1 ↔ 2 ↔ … ↔ n ↔ -1``."""
    if n == 1:
        return ((-1,), (1,))
    pairs: list[tuple[int, ...]] = [
        clause for v in range(1, n) for clause in ((-v, v + 1), (v, -(v + 1)))
    ]
    return (*pairs, (1, n), (-1, -n))


Classes: TypeAlias = dict[Clauses, int]


@cache
def classes(n: int) -> Classes:
    """Every entry with ``n`` variables and clauses of at most 2 literals.

    Returns:
        The number of automorphisms of each entry, by its canonical form. The entries
        are ordered by number of clauses, then by their canonical forms.
    """
    candidates: list[Clauses] = [cycle(n)]
    if n > 1:
        candidates += [new for old in classes(n - 1) for new in extensions(old, n)]
    found: Classes = {}
    # Most candidates are alike, so drop the plain repeats before the slower search.
    for candidate in {tuple(sorted(tuple(sorted(c)) for c in new)) for new in candidates}:
        form: Clauses
        automorphisms: int
        form, automorphisms = first_form(candidate, n)
        found[form] = automorphisms
    return {form: found[form] for form in sorted(found, key=lambda f: (len(f), f))}
