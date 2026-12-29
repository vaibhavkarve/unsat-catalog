"""Write ``data/n<number>.jsonl``: the minimally unsatisfiable CNFs, one per class.

normal-form lists the first CNF of each class in sorted order, with its number of
automorphisms. To each, this script adds whether the CNF is `saturated`.

``data/graphs-n<number>.jsonl`` has the graphs of those entries (see `graphs`).

``data/`` also has ``n<number>-max2lit.jsonl`` for 5 to 8 variables: the entries whose
clauses have at most 2 literals. `two_literals` lists these, much faster.

With ``--listed FOLDER``, write ``n5-max3lit.jsonl.gz`` instead: the entries with 5 variables
and clauses of at most 3 literals. This file is too large to keep in ``data/``. Each data
release has it, and ``data/n5-max3lit.sha256`` holds the checksum of its contents.
"""

import argparse
import gzip
import hashlib
import json
import os
from collections import Counter
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import cast

from graphs import Counted, Edges, count_entries, graph_lines, minimal_graphs
from normal_form.cnf import Cnf, int_repr
from normal_form.isomorphism import enumerate_first_forms
from saturated import is_saturated
from two_literals import classes

DATA: Path = Path(__file__).resolve().parents[1] / "data"
MAX_N: int = 4
"""``data/`` has every class with at most this many variables."""
MAX_TWO_N: int = 8
"""``data/`` has every class with clauses of at most 2 literals up to this many variables."""
LISTED_N: int = 5
"""The number of variables of the file that only the releases have."""
LISTED_SIZE: int = 3
"""The most literals in a clause of that file."""


def lines(n: int, *, max_clause_size: int | None = None, processes: int = 1) -> Iterator[str]:
    """The lines of the file for ``n`` variables.

    Entries are ordered by number of clauses, then by their canonical forms. That order
    fixes the number at the end of each ``id``.

    Args:
        n: the number of variables.
        max_clause_size: the most literals in a clause, or `None` for no limit. With a
            limit, each ``id`` ends in it, because the numbers count the listed entries only.
        processes: the number of processes to search with.
    """
    numbers: Counter[int] = Counter()
    first: Cnf
    automorphisms: int
    suffix: str = "" if max_clause_size is None else f"-max{max_clause_size}lit"
    for first, automorphisms in enumerate_first_forms(
        n,
        max_clause_size=max_clause_size,
        minimally_unsat=True,
        progress=False,
        processes=processes,
    ):
        # A minimally unsatisfiable CNF has no constants, so every literal is a number.
        clauses: tuple[tuple[int, ...], ...] = cast(
            tuple[tuple[int, ...], ...], int_repr(first)
        )
        m: int = len(clauses)
        numbers[m] += 1
        entry: dict[str, object] = {
            "id": f"mu-{n}-{m}-{numbers[m]}{suffix}",
            "n": n,
            "m": m,
            "clauses": clauses,
            "automorphisms": automorphisms,
            "saturated": is_saturated(clauses, n),
        }
        yield json.dumps(entry, separators=(",", ":")) + "\n"


def two_literal_lines(n: int) -> Iterator[str]:
    """The lines of the file of entries with clauses of at most 2 literals.

    The lines are the ones that ``lines(n, max_clause_size=2)`` gives.

    Args:
        n: the number of variables.
    """
    numbers: Counter[int] = Counter()
    clauses: tuple[tuple[int, ...], ...]
    automorphisms: int
    for clauses, automorphisms in classes(n).items():
        m: int = len(clauses)
        numbers[m] += 1
        entry: dict[str, object] = {
            "id": f"mu-{n}-{m}-{numbers[m]}-max2lit",
            "n": n,
            "m": m,
            "clauses": clauses,
            "automorphisms": automorphisms,
            "saturated": is_saturated(clauses, n),
        }
        yield json.dumps(entry, separators=(",", ":")) + "\n"


def graph_files(
    files: dict[str, list[str]], *, max_n: int, missing: list[str]
) -> dict[str, list[str]]:
    """The files of the graphs of the entries.

    Args:
        files: the lines of each file of entries.
        max_n: the most variables of the files that have every entry.
        missing: lines of entries of 2 literals that no file has.

    Returns:
        The lines of each file of graphs.
    """
    counted: dict[str, dict[Edges, Counted]] = {
        name: count_entries(lines) for name, lines in files.items()
    }
    every: set[Edges] = set()
    short: set[Edges] = set(count_entries(missing))
    for name, graphs in counted.items():
        if name.endswith("-max2lit.jsonl"):
            short.update(graphs)
        else:
            every.update(graphs)
            short.update(g for g in graphs if max(map(len, g)) <= 2)
    # A subgraph has no more vertices, and no longer edges. So each family holds every
    # entry that a graph of it can contain.
    minimal: set[Edges] = minimal_graphs(every) | minimal_graphs(short)
    result: dict[str, list[str]] = {}
    for name, graphs in counted.items():
        n: int = int(name.removeprefix("n").split(".")[0].split("-")[0])
        suffix: str = "-max2lit" if n > max_n else ""
        result[f"graphs-{name}"] = list(graph_lines(n, graphs, minimal, suffix))
    return result


def write_listed(
    folder: Path, checksums: Path, *, n: int, max_clause_size: int, processes: int
) -> Path:
    """Write the gzipped file of the entries with clauses of a limited size.

    Args:
        folder: where to write the file.
        checksums: the folder of the checksum that the contents must have.
        n: the number of variables.
        max_clause_size: the most literals in a clause.
        processes: the number of processes to search with.

    Returns:
        The path of the file.

    Raises:
        ValueError: if the contents don't have the expected checksum.
    """
    name: str = f"n{n}-max{max_clause_size}lit"
    folder.mkdir(parents=True, exist_ok=True)
    path: Path = folder / f"{name}.jsonl.gz"
    digest: hashlib._Hash = hashlib.sha256()
    # No file name or time in the header, so that the same entries give the same file.
    with path.open("wb") as raw, gzip.GzipFile("", "wb", fileobj=raw, mtime=0) as file:
        line: str
        for line in lines(n, max_clause_size=max_clause_size, processes=processes):
            content: bytes = line.encode()
            digest.update(content)
            file.write(content)
    record: Path = checksums / f"{name}.sha256"
    expected: str = record.read_text().split()[0]
    if digest.hexdigest() != expected:
        raise ValueError(f"{path} has checksum {digest.hexdigest()}, but {record} differs.")
    return path


def main(arguments: Sequence[str] | None = None) -> None:
    """Write the data files, and the versions that wrote them.

    Args:
        arguments: the command line arguments, or `None` to read them from ``sys.argv``.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="Build the data.")
    parser.add_argument("--max-n", type=int, default=MAX_N, help="most variables")
    parser.add_argument(
        "--max-two-n", type=int, default=MAX_TWO_N, help="most variables for 2 literals"
    )
    parser.add_argument("--out", type=Path, default=DATA, help="folder to write to")
    parser.add_argument(
        "--listed", type=Path, help=f"write only the {LISTED_N}-variable file, to this folder"
    )
    options: argparse.Namespace = parser.parse_args(arguments)
    if options.listed:
        write_listed(
            options.listed,
            DATA,
            n=LISTED_N,
            max_clause_size=LISTED_SIZE,
            processes=os.cpu_count() or 1,
        )
        return
    options.out.mkdir(parents=True, exist_ok=True)
    changed: bool = False
    files: dict[str, list[str]] = {
        f"n{n}.jsonl": list(lines(n)) for n in range(1, options.max_n + 1)
    }
    # The smaller files have the entries of 2 literals already.
    for n in range(MAX_N + 1, options.max_two_n + 1):
        files[f"n{n}-max2lit.jsonl"] = list(two_literal_lines(n))
    # The graphs of 2 literals need the entries of 2 literals of every smaller size.
    missing: list[str] = [
        line
        for n in range(options.max_n + 1, min(MAX_N, options.max_two_n) + 1)
        for line in two_literal_lines(n)
    ]
    files.update(graph_files(files, max_n=options.max_n, missing=missing))
    name: str
    content: list[str]
    for name, content in files.items():
        path: Path = options.out / name
        text: str = "".join(content)
        changed |= not path.exists() or path.read_text() != text
        path.write_text(text)
    record: Path = options.out / "versions.json"
    before: dict[str, str] = json.loads(record.read_text()) if record.exists() else {}
    versions: dict[str, str] = {
        name: version(name) for name in ("normal-form", "canonaut", "multihypergraph")
    }
    # The date stays while the same versions write the same files.
    same: bool = not changed and versions.items() <= before.items()
    today: str = datetime.now(UTC).date().isoformat()
    versions["generated"] = before.get("generated", today) if same else today
    record.write_text(json.dumps(versions, indent=2) + "\n")


if __name__ == "__main__":
    main()
