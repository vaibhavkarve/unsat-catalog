"""Check every entry in ``data/``, and the smaller files against a separate search."""

import gzip
import hashlib
import itertools as it
import json
import runpy
from collections.abc import Iterator
from pathlib import Path
from types import FunctionType
from typing import NamedTuple

import pytest
from normal_form.cnf import cnf, int_repr
from normal_form.isomorphism import first_forms

from unsat_catalog import DATA_VERSION
from unsat_catalog.canonical import Clauses, canonical_form

DATA: Path = Path(__file__).resolve().parents[1] / "data"
COUNTS: dict[int, int] = {1: 1, 2: 3, 3: 39, 4: 42220}


class Row(NamedTuple):
    id: str
    n: int
    m: int
    clauses: Clauses
    automorphisms: int
    saturated: bool


def read(n: int) -> list[Row]:
    rows: list[Row] = []
    for line in (DATA / f"n{n}.jsonl").read_text().splitlines():
        entry: dict = json.loads(line)
        assert list(entry) == list(Row._fields)
        entry["clauses"] = tuple(map(tuple, entry["clauses"]))
        rows.append(Row(**entry))
    return rows


def false_under(clause: tuple[int, ...], n: int) -> int:
    """The set of assignments that make a clause false, one bit for each."""
    return sum(
        1 << x for x in range(2**n) if all((x >> (abs(v) - 1) & 1) == (v < 0) for v in clause)
    )


def saturated_by_trial(clauses: Clauses, n: int) -> bool:
    """Add every literal that can be added to every clause, and look for an assignment."""
    masks: list[int] = [false_under(c, n) for c in clauses]
    full: int = 2 ** (2**n) - 1
    for i, clause in enumerate(clauses):
        others: int = 0
        for mask in masks[:i] + masks[i + 1 :]:
            others |= mask
        for variable in set(range(1, n + 1)) - set(map(abs, clause)):
            for literal in (variable, -variable):
                if others | false_under((*clause, literal), n) == full:
                    return False
    return True


def every_minimally_unsat(n: int) -> Iterator[Clauses]:
    """Every minimally unsatisfiable CNF on the variables 1 to n, by a plain search."""
    every: list[tuple[int, ...]] = [
        tuple(sign * var for var, sign in enumerate(signs, start=1) if sign)
        for signs in it.product((0, 1, -1), repeat=n)
        if any(signs)
    ]
    masks: list[int] = [false_under(c, n) for c in every]
    full: int = 2 ** (2**n) - 1

    def grow(chosen: list[int], start: int) -> Iterator[Clauses]:
        for new in range(start, len(every)):
            picked: list[int] = [*chosen, new]
            seen: int = 0
            twice: int = 0
            for i in picked:
                twice |= seen & masks[i]
                seen |= masks[i]
            # Each clause must be the only false one under some assignment.
            if all(masks[i] & ~twice for i in picked):
                if seen != full:
                    yield from grow(picked, new + 1)
                elif len({abs(v) for i in picked for v in every[i]}) == n:
                    yield tuple(every[i] for i in picked)

    return grow([], 0)


def test_there_is_one_file_for_each_size() -> None:
    assert sorted(path.name for path in DATA.glob("n[0-9].jsonl")) == [
        f"n{n}.jsonl" for n in COUNTS
    ]


@pytest.mark.parametrize("n", COUNTS)
def test_entries(n: int) -> None:
    rows: list[Row] = read(n)
    assert len(rows) == COUNTS[n]
    assert len({row.id for row in rows}) == len(rows)
    # Different canonical forms mean that no two entries are renamings of each other.
    assert len({row.clauses for row in rows}) == len(rows)
    assert rows == sorted(rows, key=lambda row: (row.m, row.clauses))
    full: int = 2 ** (2**n) - 1
    masks: dict[tuple[int, ...], int] = {}
    for row in rows:
        assert row.n == n
        assert row.m == len(row.clauses)
        assert row.id.startswith(f"mu-{n}-{row.m}-")
        assert {abs(v) for c in row.clauses for v in c} == set(range(1, n + 1))
        seen: int = 0
        twice: int = 0
        for clause in row.clauses:
            if clause not in masks:
                masks[clause] = false_under(clause, n)
            twice |= seen & masks[clause]
            seen |= masks[clause]
        # Unsatisfiable, and removing any clause leaves an assignment that works.
        assert seen == full
        assert all(masks[c] & ~twice for c in row.clauses)
        assert row.saturated == saturated_by_trial(row.clauses, n)
        assert canonical_form(row.clauses) == row.clauses
    # normal-form, which wrote the files, agrees on the forms and the counts.
    found: list[tuple[object, int]] = [
        (int_repr(first), count)
        for first, count in first_forms(cnf(row.clauses) for row in rows)
    ]
    assert found == [(row.clauses, row.automorphisms) for row in rows]


@pytest.mark.parametrize("n", [1, 2, 3])
def test_nothing_is_missing(n: int) -> None:
    assert set(map(canonical_form, every_minimally_unsat(n))) == {r.clauses for r in read(n)}


def test_the_package_downloads_this_version() -> None:
    assert (DATA / "VERSION").read_text().strip() == DATA_VERSION


def test_the_limited_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    generate: dict = runpy.run_path(str(DATA.parent / "scripts" / "generate.py"))
    short: list[str] = [
        line
        for line in (DATA / "n3.jsonl").read_text().splitlines()
        if max(map(len, json.loads(line)["clauses"])) <= 2
    ]
    listed: list[str] = list(generate["lines"](3, max_clause_size=2))
    entries: list[dict] = [json.loads(line) for line in listed]
    assert [entry["clauses"] for entry in entries] == [
        json.loads(line)["clauses"] for line in short
    ]
    assert all(entry["id"].endswith("-max2lit") for entry in entries)

    record: Path = tmp_path / "n3-max2lit.sha256"
    record.write_text(f"{hashlib.sha256(''.join(listed).encode()).hexdigest()}  x\n")
    path: Path = generate["write_listed"](
        tmp_path, tmp_path, n=3, max_clause_size=2, processes=1
    )
    assert gzip.decompress(path.read_bytes()).decode() == "".join(listed)
    main: FunctionType = generate["main"]
    small: dict[str, object] = {"LISTED_N": 3, "LISTED_SIZE": 2, "DATA": tmp_path}
    for name, value in small.items():
        monkeypatch.setitem(main.__globals__, name, value)
    path.unlink()
    main(["--listed", str(tmp_path)])
    assert path.is_file()
    record.write_text("0  x\n")
    with pytest.raises(ValueError, match="checksum"):
        generate["write_listed"](tmp_path, tmp_path, n=3, max_clause_size=2, processes=1)
