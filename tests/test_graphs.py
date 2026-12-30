"""Check the graph files against every choice of clauses on each graph."""

import itertools as it
import json
from pathlib import Path

import pytest
from graphs import Edges, graph_of
from pysat.solvers import Minisat22

DATA: Path = Path(__file__).resolve().parents[1] / "data"


def read(name: str) -> list[dict]:
    lines: list[str] = (DATA / name).read_text().splitlines()
    return [json.loads(line) for line in lines]


def satisfiable(clauses: list[tuple[int, ...]]) -> bool:
    with Minisat22(bootstrap_with=clauses) as solver:
        return solver.solve()


def every_cnf_satisfiable(edges: Edges) -> bool:
    """Try every choice of distinct clauses on the edges."""
    choices: list[list[tuple[tuple[int, ...], ...]]] = []
    for edge, group in it.groupby(edges):
        on_edge: list[tuple[int, ...]] = [
            tuple(sign * v for sign, v in zip(signs, edge, strict=True))
            for signs in it.product((1, -1), repeat=len(edge))
        ]
        choices.append(list(it.combinations(on_edge, len(list(group)))))
    # A graph with more copies of an edge than there are clauses on it has no CNF.
    return all(choices) and all(
        satisfiable([c for part in chosen for c in part]) for chosen in it.product(*choices)
    )


def edges_of(rows: list[tuple[int, ...]]) -> Edges:
    return tuple(sorted(rows, key=lambda edge: (len(edge), edge)))


@pytest.mark.parametrize("n", [1, 2, 3])
def test_minimal_and_saturated_by_trial(n: int) -> None:
    for row in read(f"graphs-n{n}.jsonl"):
        edges: Edges = tuple(map(tuple, row["edges"]))
        minimal: bool = all(
            every_cnf_satisfiable(edges[:i] + edges[i + 1 :]) for i in range(len(edges))
        )
        assert row["minimal"] == minimal, row
        longer: list[Edges] = [
            edges_of([*edges[:i], *edges[i + 1 :], tuple(sorted((*edge, v)))])
            for i, edge in enumerate(edges)
            for v in range(1, n + 2)
            if v not in edge
        ]
        assert row["saturated"] == all(map(every_cnf_satisfiable, longer)), row


@pytest.mark.parametrize("name", [path.name for path in sorted(DATA.glob("graphs-*.jsonl"))])
def test_graphs_count_the_entries(name: str) -> None:
    rows: list[dict] = read(name)
    entries: list[dict] = read(name.removeprefix("graphs-"))
    found: dict[Edges, list[bool]] = {}
    for entry in entries:
        found.setdefault(graph_of(entry["clauses"]), []).append(entry["saturated"])
    assert len(rows) == len(found)
    assert len({row["id"] for row in rows}) == len(rows)
    for row in rows:
        saturated: list[bool] = found[tuple(map(tuple, row["edges"]))]
        assert (row["cnfs"], row["saturated_cnfs"]) == (len(saturated), sum(saturated))
        assert row["m"] == len(row["edges"])
        assert row["saturated"] == (row["minimal"] and all(saturated))
        assert row["witness_saturated"] == any(saturated)
