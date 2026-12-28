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
    automorphisms INTEGER NOT NULL
);
CREATE UNIQUE INDEX entries_by_clauses ON entries (clauses);
CREATE INDEX entries_by_size ON entries (n, m);
CREATE TABLE meta (name TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def clauses_text(clauses: Sequence[Sequence[int]]) -> str:
    """Write clauses as the database stores them: JSON without spaces."""
    return json.dumps(clauses, separators=(",", ":"))


def _rows(data: Path) -> Iterator[tuple[str, int, int, str, int]]:
    """Read every entry of the files ``n<number>.jsonl``, smallest number first."""
    for path in sorted(data.glob("n[0-9].jsonl"), key=lambda p: int(p.stem[1:])):
        with path.open() as file:
            for line in file:
                entry: dict = json.loads(line)
                yield (
                    entry["id"],
                    entry["n"],
                    entry["m"],
                    clauses_text(entry["clauses"]),
                    entry["automorphisms"],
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
        **{name: built[name] for name in ("normal-form", "canonaut")},
        "data": (data / "VERSION").read_text().strip(),
        "code": version("unsat-catalog"),
    }
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.executescript(SCHEMA)
        connection.executemany("INSERT INTO entries VALUES (?, ?, ?, ?, ?)", _rows(data))
        connection.executemany("INSERT INTO meta VALUES (?, ?)", meta.items())
    (out / f"{DATABASE_NAME}.gz").write_bytes(gzip.compress(database.read_bytes(), mtime=0))
    return database


def main(arguments: Sequence[str]) -> None:
    """Bundle the data folder named first into the folder named second."""
    bundle(Path(arguments[0]), Path(arguments[1]))


if __name__ == "__main__":
    main(sys.argv[1:])
