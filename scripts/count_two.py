"""Count the entries whose clauses have at most 2 literals, for any number of variables.

No search is needed, because these CNFs are fully classified: H. Abbasizanjani and
O. Kullmann, *The classification of minimally unsatisfiable 2-CNFs*, arXiv:2003.03639.
The number of clauses is the number of variables ``n`` plus the *deficiency* ``k``, which
is between 1 and ``n``.

* For ``k = 1`` there are ``(n + 1)**2 // 4`` classes (their Corollary 6.28).
* For ``k >= 2``, the implications ``x → y`` of a CNF form ``2k`` cycles joined in a ring.
  A CNF is given by ``3k`` whole numbers that add up to ``n - k``: the lengths of the
  paths in the ring. Turning the ring over, or rotating it, gives the same class. So the
  classes are counted with Burnside's lemma: the mean, over these ``4k`` symmetries, of
  how many choices of the numbers a symmetry leaves unchanged.
"""

from collections import Counter
from collections.abc import Sequence


def unchanged(permutation: Sequence[int], total: int) -> int:
    """Count the lists of whole numbers adding to ``total`` that ``permutation`` keeps.

    A list is kept when the numbers along each cycle of the permutation are equal.
    """
    ways: list[int] = [1] + [0] * total
    seen: set[int] = set()
    for start in range(len(permutation)):
        length: int = 0
        position: int = start
        while position not in seen:
            seen.add(position)
            position = permutation[position]
            length += 1
        if length:
            for i in range(length, total + 1):
                ways[i] += ways[i - length]
    return ways[total]


def of_deficiency(n: int, k: int) -> int:
    """The number of entries with ``n`` variables, ``n + k`` clauses, at most 2 literals.

    Args:
        n: the number of variables.
        k: the deficiency, from 1 to ``n``.
    """
    if k == 1:
        return (n + 1) ** 2 // 4
    fixed: int = 0
    for r in range(2 * k):
        # The first 2k positions are paths on one side of an overlap of two cycles, and
        # the last k positions are the overlaps.
        rotation: list[int] = [(j + r) % (2 * k) for j in range(2 * k)]
        rotation += [2 * k + (j + r) % k for j in range(k)]
        reflection: list[int] = [(k - j + r) % (2 * k) for j in range(2 * k)]
        reflection += [2 * k + (r - j - 1) % k for j in range(k)]
        fixed += unchanged(rotation, n - k) + unchanged(reflection, n - k)
    return fixed // (4 * k)


def count(n: int) -> Counter[int]:
    """The number of entries of ``n`` variables and clauses of at most 2 literals.

    Returns:
        The number of entries for each number of clauses.
    """
    return Counter({n + k: of_deficiency(n, k) for k in range(1, n + 1)})
