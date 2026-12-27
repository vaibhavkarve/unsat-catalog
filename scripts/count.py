"""Count the entries whose clauses have at most ``k`` literals, without listing them.

The search grows a CNF one clause at a time. A clause is kept only if every clause, the
new one included, is still needed: some assignment falsifies that clause and no other.
Of all the renamings and flippings of a CNF, only the first in sorted order is grown.
When the CNF becomes unsatisfiable, the CNF is minimally unsatisfiable, and is counted.

Run ``just count`` (about 10 minutes on 4 cores) to rewrite ``benchmarks/short-clauses.json``.
"""

import json
import multiprocessing
import time
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from functools import cache, partial
from itertools import combinations, permutations, product
from pathlib import Path
from typing import NamedTuple, TypeAlias

import numpy as np
from numpy.typing import NDArray

ROOT: Path = Path(__file__).resolve().parents[1]
RESULTS: Path = ROOT / "benchmarks" / "short-clauses.json"
MAX_SIZE: int = 3
# The first tasks of this many clauses are shared out between the processes.
SPLIT: int = 3


class Clauses(NamedTuple):
    """The clauses that a CNF can have, and what renaming and flipping do to them."""

    # Bit ``a`` of ``falsifies[c]`` is set if assignment ``a`` falsifies clause ``c``.
    falsifies: NDArray[np.int64]
    variables: list[int]
    # ``images[c, :, g]`` is the set of one clause, the image of clause ``c`` under
    # renaming-and-flipping number ``g`` (number 0 changes nothing). A set of clauses is
    # an integer of several 64-bit words, with clause 0 at the highest bit, so that of two
    # sets of the same size, the first in sorted order is the larger integer.
    images: NDArray[np.uint64]


@cache
def clauses(n: int, k: int) -> Clauses:
    """The clauses of at most ``k`` literals on ``n`` variables, longest first."""
    found: list[tuple[tuple[int, bool], ...]] = [
        tuple(zip(chosen, signs, strict=True))
        for size in range(min(k, n), 0, -1)
        for chosen in combinations(range(n), size)
        for signs in product((False, True), repeat=size)
    ]
    number: dict[frozenset[tuple[int, bool]], int] = {
        frozenset(clause): c for c, clause in enumerate(found)
    }
    falsifies: list[int] = [
        sum(1 << a for a in range(1 << n) if all(a >> v & 1 == neg for v, neg in clause))
        for clause in found
    ]
    maps: list[tuple[tuple[int, ...], tuple[bool, ...]]] = list(
        product(permutations(range(n)), product((False, True), repeat=n))
    )
    images: NDArray[np.uint64] = np.zeros(
        (len(found), (len(found) + 63) // 64, len(maps)), dtype=np.uint64
    )
    for c, clause in enumerate(found):
        for g, (names, flips) in enumerate(maps):
            d: int = number[frozenset((names[v], neg ^ flips[v]) for v, neg in clause)]
            images[c, d // 64, g] = 1 << (63 - d % 64)
    variables: list[int] = [sum(1 << v for v, _ in clause) for clause in found]
    return Clauses(np.array(falsifies, dtype=np.int64), variables, images)


def is_first(image: NDArray[np.uint64]) -> bool:
    """Is the set of clauses ``image[:, 0]`` the first in sorted order among its images?"""
    own: NDArray[np.uint64] = image[:, :1]
    larger: NDArray[np.bool_] = image[-1] > own[-1]
    for word in range(len(image) - 2, -1, -1):
        larger = (image[word] > own[word]) | ((image[word] == own[word]) & larger)
    return not larger.any()


class Node(NamedTuple):
    """A CNF in the search."""

    chosen: tuple[int, ...]
    # For each clause, the assignments that falsify that clause and no other.
    private: tuple[int, ...]
    covered: int
    image: NDArray[np.uint64]
    # The clauses that can still be added.
    candidates: NDArray[np.intp]


def root(n: int, k: int) -> Node:
    """The CNF with no clauses."""
    known: Clauses = clauses(n, k)
    image: NDArray[np.uint64] = np.zeros(known.images.shape[1:], dtype=np.uint64)
    return Node((), (), 0, image, np.arange(len(known.variables)))


def children(node: Node, n: int, k: int, found: Counter[int]) -> Iterator[Node]:
    """The CNFs with one clause more. The unsatisfiable ones are counted in ``found``."""
    known: Clauses = clauses(n, k)
    full: int = (1 << (1 << n)) - 1
    falsifies: NDArray[np.int64] = known.falsifies[node.candidates]
    # What the candidates from position i on can cover, together.
    rest: NDArray[np.int64] = np.bitwise_or.accumulate(falsifies[::-1])[::-1]
    for i, c in enumerate(node.candidates.tolist()):
        if node.covered | int(rest[i]) != full:
            return
        new: int = int(falsifies[i])
        covered: int = node.covered | new
        private: tuple[int, ...] = (
            *(p & ~new for p in node.private),
            new & ~node.covered,
        )
        chosen: tuple[int, ...] = (*node.chosen, c)
        if covered == full:
            used: int = 0
            for d in chosen:
                used |= known.variables[d]
            if used == (1 << n) - 1 and is_first(node.image | known.images[c]):
                found[len(chosen)] += 1
            continue
        later: NDArray[np.int64] = falsifies[i + 1 :]
        keep: NDArray[np.bool_] = (later & ~covered) != 0
        for p in private:
            keep &= (p & ~later) != 0
        together: NDArray[np.int64] = np.bitwise_or.accumulate(np.append(later[keep], 0))
        if covered | int(together[-1]) != full:
            continue
        image: NDArray[np.uint64] = node.image | known.images[c]
        if is_first(image):
            yield Node(chosen, private, covered, image, node.candidates[i + 1 :][keep])


def below(node: Node, n: int, k: int) -> Counter[int]:
    """How many entries grow from ``node``, for each number of clauses."""
    found: Counter[int] = Counter()
    stack: list[Node] = [node]
    while stack:
        stack.extend(children(stack.pop(), n, k, found))
    return found


Mapper: TypeAlias = Callable[
    [Callable[[Node], Counter[int]], Iterable[Node]], Iterable[Counter[int]]
]


def count(n: int, k: int, mapper: Mapper = map) -> Counter[int]:
    """The number of entries of ``n`` variables and clauses of at most ``k`` literals.

    Args:
        n: The number of variables.
        k: The largest number of literals in a clause.
        mapper: ``map``, or the ``imap_unordered`` of a pool of processes.

    Returns:
        The number of entries for each number of clauses.
    """
    found: Counter[int] = Counter()
    nodes: list[Node] = [root(n, k)]
    for _ in range(SPLIT):
        nodes = [child for node in nodes for child in children(node, n, k, found)]
    for part in mapper(partial(below, n=n, k=k), nodes):
        found.update(part)
    return found


def write(path: Path, largest: int) -> None:
    """Count the entries of 1 to ``largest`` variables, and write the counts to ``path``."""
    rows: list[dict[str, object]] = []
    with multiprocessing.Pool() as pool:
        for n in range(1, largest + 1):
            start: float = time.perf_counter()
            found: Counter[int] = count(n, MAX_SIZE, pool.imap_unordered)
            print(f"{n} variables: {found.total():,} in {time.perf_counter() - start:.0f} s")
            rows.append({"n": n, "by_clauses": dict(sorted(found.items()))})
    path.write_text(json.dumps({"max_clause_size": MAX_SIZE, "rows": rows}, indent=2) + "\n")


if __name__ == "__main__":
    write(RESULTS, largest=5)
