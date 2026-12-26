"""Write ``data/n<number>.jsonl``: the minimally unsatisfiable CNFs, one per class.

normal-form enumerates the classes. Each one is then rewritten in the canonical form of
`unsat_catalogue.canonical`, so the files don't depend on how normal-form picks a CNF.
"""

import argparse
import json
from collections import Counter
from collections.abc import Iterator, Sequence
from importlib.metadata import version
from pathlib import Path

from normal_form.cnf import int_repr
from normal_form.isomorphism import enumerate_cnfs

from unsat_catalogue.canonical import Canonical, canonicalise

DATA: Path = Path(__file__).resolve().parents[1] / "data"
MAX_N: int = 4
"""``data/`` has every class with at most this many variables."""


def lines(n: int) -> Iterator[str]:
    """The lines of the file for ``n`` variables.

    Entries are ordered by number of clauses, then by their canonical forms. That order
    fixes the number at the end of each ``id``.
    """
    found: list[Canonical] = sorted(
        (
            canonicalise([int(str(x)) for x in row] for row in int_repr(cnf_instance))
            for cnf_instance in enumerate_cnfs(n, minimally_unsat=True, progress=False)
        ),
        key=lambda item: (len(item.clauses), item.clauses),
    )
    numbers: Counter[int] = Counter()
    for item in found:
        m: int = len(item.clauses)
        numbers[m] += 1
        entry: dict[str, object] = {
            "id": f"mu-{n}-{m}-{numbers[m]}",
            "n": n,
            "m": m,
            "clauses": item.clauses,
            "automorphisms": item.automorphisms,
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
    for n in range(1, options.max_n + 1):
        (options.out / f"n{n}.jsonl").write_text("".join(lines(n)))
    versions: dict[str, str] = {name: version(name) for name in ("normal-form", "canonaut")}
    (options.out / "versions.json").write_text(json.dumps(versions, indent=2) + "\n")


if __name__ == "__main__":
    main()
