"""Pack the JSON Lines files of ``data/`` into one SQLite database.

Run ``python -m unsat_catalog.bundle data dist``. It writes ``unsat-catalog.db``, and a
gzipped copy of it, into the second folder.
"""

import gzip
import json
import sqlite3
import sys
from collections.abc import Iterator, Sequence
from contextlib import closing
from importlib.metadata import version
from pathlib import Path

DATABASE_NAME: str = "unsat-catalog.db"
SCHEMA: str = """
CREATE TABLE entries (
    id TEXT PRIMARY KEY,
    n INTEGER NOT NULL,
    m INTEGER NOT NULL,
    clauses TEXT NOT NULL,
    automorphisms INTEGER NOT NULL,
    saturated INTEGER NOT NULL
);
CREATE TABLE graphs (
    id TEXT PRIMARY KEY,
    n INTEGER NOT NULL,
    m INTEGER NOT NULL,
    edges TEXT NOT NULL,
    cnfs INTEGER NOT NULL,
    saturated_cnfs INTEGER NOT NULL,
    minimal INTEGER NOT NULL,
    saturated INTEGER NOT NULL,
    witness_saturated INTEGER NOT NULL
);
CREATE INDEX graphs_by_size ON graphs (n, m);
CREATE UNIQUE INDEX entries_by_clauses ON entries (clauses);
CREATE INDEX entries_by_size ON entries (n, m);
CREATE TABLE meta (name TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def clauses_text(clauses: Sequence[Sequence[int]]) -> str:
    """Write clauses as the database stores them: JSON without spaces."""
    return json.dumps(clauses, separators=(",", ":"))


def _lines(data: Path, prefix: str) -> Iterator[dict]:
    """Read the files ``<prefix>n<number>.jsonl``, smallest number first."""
    paths: list[Path] = sorted(
        data.glob(f"{prefix}n[0-9].jsonl"), key=lambda p: int(p.stem.removeprefix(prefix)[1:])
    )
    for path in paths:
        with path.open() as file:
            yield from map(json.loads, file)


def _rows(data: Path) -> Iterator[tuple[str, int, int, str, int, bool]]:
    """Read every entry, as a row of the table ``entries``."""
    for entry in _lines(data, ""):
        yield (
            entry["id"],
            entry["n"],
            entry["m"],
            clauses_text(entry["clauses"]),
            entry["automorphisms"],
            entry["saturated"],
        )


def _graph_rows(
    data: Path,
) -> Iterator[tuple[str, int, int, str, int, int, bool, bool, bool]]:
    """Read every graph, as a row of the table ``graphs``."""
    for entry in _lines(data, "graphs-"):
        yield (
            entry["id"],
            entry["n"],
            entry["m"],
            clauses_text(entry["edges"]),
            entry["cnfs"],
            entry["saturated_cnfs"],
            entry["minimal"],
            entry["saturated"],
            entry["witness_saturated"],
        )


def bundle(data: Path, out: Path) -> Path:
    """Build the database, and a gzipped copy of it.

    Args:
        data: the folder with ``VERSION``, ``versions.json`` and the JSON Lines files.
        out: the folder to write to.

    Returns:
        The path of the database.
    """
    out.mkdir(parents=True, exist_ok=True)
    database: Path = out / DATABASE_NAME
    database.unlink(missing_ok=True)
    built: dict[str, str] = json.loads((data / "versions.json").read_text())
    meta: dict[str, str] = {
        **{name: built[name] for name in ("normal-form", "canonaut", "multihypergraph")},
        "data": (data / "VERSION").read_text().strip(),
        "code": version("unsat-catalog"),
    }
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.executescript(SCHEMA)
        connection.executemany("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?)", _rows(data))
        connection.executemany(
            "INSERT INTO graphs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", _graph_rows(data)
        )
        connection.executemany("INSERT INTO meta VALUES (?, ?)", meta.items())
    (out / f"{DATABASE_NAME}.gz").write_bytes(gzip.compress(database.read_bytes(), mtime=0))
    return database


def main(arguments: Sequence[str]) -> None:
    """Bundle the data folder named first into the folder named second."""
    bundle(Path(arguments[0]), Path(arguments[1]))


if __name__ == "__main__":
    main(sys.argv[1:])
