"""Read the catalog of small minimally unsatisfiable CNFs.

```pycon
>>> from unsat_catalog import Catalog, Entry
>>> catalog: Catalog = Catalog.download()
>>> catalog.get("mu-2-3-1")
Entry(id='mu-2-3-1', n=2, m=3, clauses=((-2,), (-1,), (1, 2)), automorphisms=2,
      saturated=False)
>>> list(catalog.select(n=3, m=4))  # 10 entries, shortened here
[Entry(id='mu-3-4-1', n=3, m=4, clauses=((-3,), (-2,), (-1,), (1, 2, 3)), automorphisms=6,
       saturated=False),
 Entry(id='mu-3-4-2', n=3, m=4, clauses=((-3,), (-2,), (-1, 2), (1, 2, 3)), automorphisms=1,
       saturated=False),
 ...]
>>> catalog.find([[7], [-7, 9], [-9]])
Entry(id='mu-2-3-1', n=2, m=3, clauses=((-2,), (-1,), (1, 2)), automorphisms=2,
      saturated=False)

```

Only the standard library is needed.
"""

import gzip
import json
import os
import sqlite3
import urllib.request
from collections.abc import Iterable, Iterator
from pathlib import Path
from types import TracebackType
from typing import NamedTuple, Self

from unsat_catalog.bundle import DATABASE_NAME, clauses_text
from unsat_catalog.canonical import Clauses, canonical_form, renumber

__all__: list[str] = ["DATA_VERSION", "Catalog", "Entry", "Graph", "canonical_form"]

DATA_VERSION: str = "0.0.5"
"""The version of the data that `Catalog.download` fetches unless told otherwise."""
RELEASES: str = "https://github.com/vaibhavkarve/unsat-catalog/releases/download"
_COLUMNS: str = "id, n, m, clauses, automorphisms, saturated"
_GRAPH_COLUMNS: str = (
    "id, n, m, edges, cnfs, saturated_cnfs, minimal, saturated, witness_saturated"
)


class Entry(NamedTuple):
    """One minimally unsatisfiable CNF of the catalog.

    Attributes:
        id: ``mu-<n>-<m>-<number>``.
        n: the number of variables.
        m: the number of clauses.
        clauses: the canonical form of the CNF.
        automorphisms: how many ways of renaming and flipping variables give back
            the same CNF.
        saturated: whether adding any literal to any clause makes the CNF satisfiable.
    """

    id: str
    n: int
    m: int
    clauses: Clauses
    automorphisms: int
    saturated: bool


class Graph(NamedTuple):
    """The graph of one or more entries, up to isomorphism.

    The graph of a CNF has one edge for each clause: the set of its variables. A graph is
    unsatisfiable if some CNF on it is, so each of these graphs is.

    Attributes:
        id: ``g-<n>-<m>-<number>``.
        n: the number of vertices.
        m: the number of edges, each counted as often as it occurs.
        edges: the edges, on the vertices 1 to ``n``.
        cnfs: the number of entries with this graph.
        saturated_cnfs: the number of those entries that are saturated.
        minimal: whether deleting any one edge leaves a graph on which every CNF is
            satisfiable.
        saturated: whether adding a vertex to any one edge gives a graph on which every
            CNF is satisfiable. A saturated graph is minimal.
        witness_saturated: whether some CNF on the graph is saturated. A saturated graph
            is witness-saturated.
    """

    id: str
    n: int
    m: int
    edges: tuple[tuple[int, ...], ...]
    cnfs: int
    saturated_cnfs: int
    minimal: bool
    saturated: bool
    witness_saturated: bool


def _graph(row: tuple[str, int, int, str, int, int, int, int, int]) -> Graph:
    """Turn a row of the database into a `Graph`."""
    name: str
    n: int
    m: int
    edges: str
    cnfs: int
    saturated_cnfs: int
    minimal: int
    saturated: int
    witness_saturated: int
    name, n, m, edges, cnfs, saturated_cnfs, minimal, saturated, witness_saturated = row
    return Graph(
        name,
        n,
        m,
        tuple(map(tuple, json.loads(edges))),
        cnfs,
        saturated_cnfs,
        bool(minimal),
        bool(saturated),
        bool(witness_saturated),
    )


def _entry(row: tuple[str, int, int, str, int, int]) -> Entry:
    """Turn a row of the database into an `Entry`."""
    name: str
    n: int
    m: int
    clauses: str
    automorphisms: int
    saturated: int
    name, n, m, clauses, automorphisms, saturated = row
    return Entry(
        name,
        n,
        m,
        tuple(map(tuple, json.loads(clauses))),
        automorphisms,
        bool(saturated),
    )


def _cache_folder() -> Path:
    """The folder that downloads are kept in."""
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "unsat-catalog"


class Catalog:
    """The catalog, read from its SQLite database."""

    def __init__(self, database: Path) -> None:
        """Open a database that is already on disk.

        Raises:
            FileNotFoundError: if there is no file at ``database``.
        """
        if not database.is_file():
            raise FileNotFoundError(database)
        self._connection: sqlite3.Connection = sqlite3.connect(
            f"{database.resolve().as_uri()}?mode=ro", uri=True
        )

    @classmethod
    def download(
        cls,
        data_version: str = DATA_VERSION,
        *,
        cache: Path | None = None,
        releases: str = RELEASES,
    ) -> Self:
        """Open a released version of the data, downloading it the first time.

        Args:
            data_version: the version of the data.
            cache: the folder to keep it in. By default ``~/.cache/unsat-catalog``.
            releases: the address that the releases are under.
        """
        folder: Path = cache or _cache_folder()
        database: Path = folder / f"{data_version}-{DATABASE_NAME}"
        if not database.exists():
            url: str = f"{releases}/data-v{data_version}/{DATABASE_NAME}.gz"
            with urllib.request.urlopen(url) as response:
                content: bytes = gzip.decompress(response.read())
            folder.mkdir(parents=True, exist_ok=True)
            partial: Path = database.with_suffix(f".{os.getpid()}.part")
            partial.write_bytes(content)
            partial.replace(database)
        return cls(database)

    def __enter__(self) -> Self:
        """Return the catalog, to close it at the end of a ``with`` block."""
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close the catalog."""
        self.close()

    def close(self) -> None:
        """Close the database."""
        self._connection.close()

    @property
    def versions(self) -> dict[str, str]:
        """The versions of the data, and of what built it."""
        return dict(self._connection.execute("SELECT name, value FROM meta"))

    def _one(self, column: str, value: str) -> Entry | None:
        """Return the entry that has ``value`` in ``column``, if there is one."""
        row: tuple[str, int, int, str, int, int] | None = self._connection.execute(
            f"SELECT {_COLUMNS} FROM entries WHERE {column} = ?", (value,)
        ).fetchone()
        return None if row is None else _entry(row)

    def get(self, entry_id: str) -> Entry | None:
        """Return the entry with this ``id``, or `None`."""
        return self._one("id", entry_id)

    def select(
        self, *, n: int | None = None, m: int | None = None, saturated: bool | None = None
    ) -> Iterator[Entry]:
        """List entries, optionally only some of them.

        Args:
            n: only entries with this many variables.
            m: only entries with this many clauses.
            saturated: only entries that are saturated, or only ones that aren't.
        """
        rows: sqlite3.Cursor = self._connection.execute(
            f"SELECT {_COLUMNS} FROM entries "
            "WHERE (:n IS NULL OR n = :n) AND (:m IS NULL OR m = :m) "
            "AND (:saturated IS NULL OR saturated = :saturated) ORDER BY rowid",
            {"n": n, "m": m, "saturated": saturated},
        )
        return map(_entry, rows)

    def graphs(
        self,
        *,
        n: int | None = None,
        m: int | None = None,
        minimal: bool | None = None,
        saturated: bool | None = None,
        witness_saturated: bool | None = None,
    ) -> Iterator[Graph]:
        """List the graphs of the entries, optionally only some of them.

        Args:
            n: only graphs with this many vertices.
            m: only graphs with this many edges.
            minimal: only graphs that are minimal, or only ones that aren't.
            saturated: only graphs that are saturated, or only ones that aren't.
            witness_saturated: only graphs that are witness-saturated, or only ones that
                aren't.
        """
        rows: sqlite3.Cursor = self._connection.execute(
            f"SELECT {_GRAPH_COLUMNS} FROM graphs "
            "WHERE (:n IS NULL OR n = :n) AND (:m IS NULL OR m = :m) "
            "AND (:minimal IS NULL OR minimal = :minimal) "
            "AND (:saturated IS NULL OR saturated = :saturated) "
            "AND (:witness IS NULL OR witness_saturated = :witness) ORDER BY rowid",
            {
                "n": n,
                "m": m,
                "minimal": minimal,
                "saturated": saturated,
                "witness": witness_saturated,
            },
        )
        return map(_graph, rows)

    def find(self, clauses: Iterable[Iterable[int]]) -> Entry | None:
        """Return the entry in the same class as a CNF, or `None`.

        Two CNFs are in the same class if renaming and flipping variables turns one into
        the other.

        `None` means that the CNF is not minimally unsatisfiable, or that it has more
        variables than the catalog has. Variables can be any positive integers.
        """
        largest: int = self._connection.execute("SELECT max(n) FROM entries").fetchone()[0]
        try:
            numbered: Clauses = renumber(clauses)
        except ValueError:
            return None
        if len({abs(x) for c in numbered for x in c}) > largest:
            return None
        return self._one("clauses", clauses_text(canonical_form(numbered)))
