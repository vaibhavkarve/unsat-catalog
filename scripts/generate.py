"""Write ``data/n<number>.jsonl``: the minimally unsatisfiable CNFs, one per class.

normal-form enumerates the classes. Each one is then rewritten as the first CNF of its class
in sorted order, so the files don't depend on which CNF the enumeration picks.
"""

import argparse
import json
from collections import Counter
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

from normal_form.cnf import int_repr
from normal_form.isomorphism import enumerate_cnfs, first_forms

DATA: Path = Path(__file__).resolve().parents[1] / "data"
MAX_N: int = 4
"""``data/`` has every class with at most this many variables."""


def lines(n: int) -> Iterator[str]:
    """The lines of the file for ``n`` variables.

    Entries are ordered by number of clauses, then by their canonical forms. That order
    fixes the number at the end of each ``id``.
    """
    found: list[tuple[tuple[tuple[object, ...], ...], int]] = sorted(
        (
            (int_repr(first), automorphisms)
            for first, automorphisms in first_forms(
                enumerate_cnfs(n, minimally_unsat=True, progress=False)
            )
        ),
        key=lambda item: (len(item[0]), item[0]),
    )
    numbers: Counter[int] = Counter()
    clauses: tuple[tuple[object, ...], ...]
    automorphisms: int
    for clauses, automorphisms in found:
        m: int = len(clauses)
        numbers[m] += 1
        entry: dict[str, object] = {
            "id": f"mu-{n}-{m}-{numbers[m]}",
            "n": n,
            "m": m,
            "clauses": clauses,
            "automorphisms": automorphisms,
        }
        yield json.dumps(entry, separators=(",", ":")) + "\n"


def main(arguments: Sequence[str] | None = None) -> None:
    """Write the data files, and the versions that wrote them.

    Args:
        arguments: the command line arguments, or `None` to read them from ``sys.argv``.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="Build the data.")
    parser.add_argument("--max-n", type=int, default=MAX_N, help="most variables")
    parser.add_argument("--out", type=Path, default=DATA, help="folder to write to")
    options: argparse.Namespace = parser.parse_args(arguments)
    options.out.mkdir(parents=True, exist_ok=True)
    changed: bool = False
    for n in range(1, options.max_n + 1):
        path: Path = options.out / f"n{n}.jsonl"
        text: str = "".join(lines(n))
        changed |= not path.exists() or path.read_text() != text
        path.write_text(text)
    record: Path = options.out / "versions.json"
    before: dict[str, str] = json.loads(record.read_text()) if record.exists() else {}
    versions: dict[str, str] = {name: version(name) for name in ("normal-form", "canonaut")}
    # The date stays while the same versions write the same files.
    same: bool = not changed and versions.items() <= before.items()
    today: str = datetime.now(UTC).date().isoformat()
    versions["generated"] = before.get("generated", today) if same else today
    record.write_text(json.dumps(versions, indent=2) + "\n")


if __name__ == "__main__":
    main()
