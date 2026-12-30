"""The graphs of the entries, and whether each is minimal or saturated.

The graph of a CNF has one edge for each clause: the set of its variables. A graph is
unsatisfiable if some CNF on it is. It is *minimal* if, besides, deleting any one edge
leaves a graph on which every CNF is satisfiable. It is *saturated* if, besides, adding a
vertex to any one edge gives such a graph. A saturated graph is always minimal. It is
*witness-saturated* if some CNF on it is saturated. A saturated graph is
always witness-saturated.

All three are read off the entries. Every unsatisfiable graph contains the graph of an
entry. An unsatisfiable CNF on a minimal graph is minimally unsatisfiable, so it is in the
class of an entry. The graph is saturated exactly if it is minimal and each of those entries
is. It is witness-saturated exactly if at least one of its entries is saturated.
"""

import json
from collections.abc import Iterable, Iterator, Sequence
from functools import cache
from typing import NamedTuple, TypeAlias

from multihypergraph.canonical import canonical_form
from multihypergraph.objects import Graph, graph

Edges: TypeAlias = tuple[tuple[int, ...], ...]
"""The edges of a graph, on the vertices 1 to n, each as often as it occurs."""


class Counted(NamedTuple):
    """How many entries have a graph.

    Attributes:
        cnfs: the number of entries with this graph.
        saturated_cnfs: the number of those that are saturated.
    """

    cnfs: int
    saturated_cnfs: int


def graph_of(clauses: Iterable[Iterable[int]]) -> Edges:
    """The graph of a CNF, as the one that stands for all graphs isomorphic to it."""
    return _canonical(graph([[abs(literal) for literal in clause] for clause in clauses]))


def _canonical(g: Graph[int]) -> Edges:
    """The canonical form of a graph, with its edges in a fixed order."""
    edges: Iterator[tuple[int, ...]] = (
        tuple(sorted(v + 1 for v in edge.elements())) for edge in canonical_form(g).elements()
    )
    return tuple(sorted(edges, key=lambda edge: (len(edge), edge)))


def deletions(edges: Edges) -> set[Edges]:
    """The graphs that deleting one edge can give, up to isomorphism.

    Args:
        edges: a graph with at least two edges.
    """
    return {
        _canonical(graph([list(e) for e in edges[:i] + edges[i + 1 :]]))
        for i in range(len(edges))
    }


def minimal_graphs(found: Iterable[Edges]) -> set[Edges]:
    """Which graphs of entries are minimal.

    Args:
        found: the graph of every entry, up to some number of variables.
    """
    entries: set[Edges] = set(found)

    @cache
    def contains_entry(edges: Edges) -> bool:
        return edges in entries or contains_smaller(edges)

    def contains_smaller(edges: Edges) -> bool:
        return len(edges) > 1 and any(map(contains_entry, deletions(edges)))

    return {edges for edges in entries if not contains_smaller(edges)}


def graph_lines(
    n: int, counted: dict[Edges, Counted], minimal: set[Edges], suffix: str = ""
) -> Iterator[str]:
    """The lines of a file of graphs on ``n`` vertices.

    Graphs are ordered by number of edges, then by the edges. That order fixes the number
    at the end of each ``id``.

    Args:
        n: the number of vertices.
        counted: the entries of each graph.
        minimal: the graphs that are minimal.
        suffix: the end of each ``id``, such as ``-max2lit``.
    """
    numbers: dict[int, int] = {}
    edges: Edges
    for edges in sorted(counted, key=lambda g: (len(g), _order(g))):
        m: int = len(edges)
        numbers[m] = numbers.get(m, 0) + 1
        count: Counted = counted[edges]
        entry: dict[str, object] = {
            "id": f"g-{n}-{m}-{numbers[m]}{suffix}",
            "n": n,
            "m": m,
            "edges": edges,
            "cnfs": count.cnfs,
            "saturated_cnfs": count.saturated_cnfs,
            "minimal": edges in minimal,
            "saturated": edges in minimal and count.saturated_cnfs == count.cnfs,
            "witness_saturated": count.saturated_cnfs > 0,
        }
        yield json.dumps(entry, separators=(",", ":")) + "\n"


def _order(edges: Edges) -> Sequence[tuple[int, tuple[int, ...]]]:
    """Put edges of fewer vertices first."""
    return [(len(edge), edge) for edge in edges]


def count_entries(lines: Iterable[str]) -> dict[Edges, Counted]:
    """The graphs of the entries of a file, with how many entries have each.

    Args:
        lines: lines of entries, as ``data/`` has them.
    """
    counted: dict[Edges, Counted] = {}
    for line in lines:
        entry: dict = json.loads(line)
        edges: Edges = graph_of(entry["clauses"])
        before: Counted = counted.get(edges, Counted(0, 0))
        counted[edges] = Counted(before.cnfs + 1, before.saturated_cnfs + entry["saturated"])
    return counted
