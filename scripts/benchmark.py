"""Time the generation of ``data/``, and estimate what 5 variables would need.

Run ``just benchmark`` (about 10 minutes). It adds a run to ``benchmarks/results.json``,
in place of an earlier run with the same versions, and rewrites the tables of the docs.
"""

import argparse
import gzip
import json
import math
import platform
import random
import tempfile
import time
import tracemalloc
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any, NamedTuple

import estimate
from generate import lines
from normal_form import _orderly, isomorphism
from normal_form.cnf import Clause, Cnf, int_repr, sorted_values

from unsat_catalog import bundle

ROOT: Path = Path(__file__).resolve().parents[1]
RESULTS: Path = ROOT / "benchmarks" / "results.json"
TABLES: Path = ROOT / "docs" / "assets" / "benchmarks.md"
YEAR: float = 365.25 * 24 * 3600
PROCESSOR: str = "/proc/cpuinfo"


def processor() -> str:
    """The name of the processor, as well as the system tells."""
    info: Path = Path(PROCESSOR)
    if info.exists():
        for line in info.read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or platform.machine()


def time_files(largest: int) -> list[dict[str, Any]]:
    """Time the generator on each file of up to ``largest`` variables."""
    files: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as folder:
        for n in range(1, largest + 1):
            start: float = time.perf_counter()
            text: str = "".join(lines(n))
            seconds: float = time.perf_counter() - start
            content: bytes = text.encode()
            Path(folder, f"n{n}.jsonl").write_bytes(content)
            files.append(
                {
                    "n": n,
                    "entries": text.count("\n"),
                    "seconds": seconds,
                    "bytes": len(content),
                    "gzip_bytes": len(gzip.compress(content)),
                }
            )
    return files


def database_ratio(largest: int) -> float:
    """How many bytes the database takes for each byte of the JSON Lines files."""
    with tempfile.TemporaryDirectory() as folder:
        data: Path = Path(folder)
        for n in range(1, largest + 1):
            (data / f"n{n}.jsonl").write_text("".join(lines(n)))
        for name in ("VERSION", "versions.json"):
            (data / name).write_text((ROOT / "data" / name).read_text())
        size: int = bundle.bundle(data, data / "out").stat().st_size
        return size / sum(path.stat().st_size for path in data.glob("n*.jsonl"))


def _timed(function: Callable[[], object]) -> float:
    start: float = time.perf_counter()
    function()
    return time.perf_counter() - start


class Search(NamedTuple):
    """An estimate of normal-form's search for minimally unsatisfiable CNFs.

    Attributes:
        nodes: how many CNFs the search extends.
        seconds: how long extending them takes, on one core.
        entries: how many minimally unsatisfiable CNFs it finds.
        examples: a few of the CNFs found, each as likely as its share of them.
    """

    nodes: float
    seconds: float
    entries: float
    examples: list[Cnf]


def sample_search(n: int, size: int, seed: int, kept: int = 40) -> Search:
    """Estimate the search for ``n`` variables by running part of it.

    The search is a tree. It starts with no clauses, and each step extends a CNF by one
    clause. At each level of the tree, only a random sample of the CNFs is kept, and each
    kept CNF stands for the ones that were dropped (Rubinstein's *stochastic
    enumeration*). The steps are normal-form's own. With a sample at least as large as
    every level, the counts are exact.

    Args:
        n: the number of variables.
        size: the most CNFs to keep at each level.
        seed: for the random numbers.
        kept: how many of the CNFs found to return.
    """
    rng: random.Random = random.Random(seed)
    # These private functions are the very steps of the search.
    clauses: list[Clause]
    tables: _orderly.Tables
    clauses, tables = search_tables(n)
    level: list[_orderly.Node] = [_orderly.root(tables)]
    weight: float = 1.0
    nodes: float = 0.0
    seconds: float = 0.0
    entries: float = 0.0
    examples: list[tuple[int, ...]] = []
    while level:
        nodes += weight * len(level)
        grown: list[_orderly.Node] = []
        listed: list[tuple[int, ...]] = []
        children: int = 0
        for parent in level:
            start: float = time.perf_counter()
            extended: list[_orderly.Child] = list(_orderly._unsat_children(tables, parent))
            seconds += weight * (time.perf_counter() - start)
            chosen: tuple[int, ...]
            is_found: bool
            child: _orderly.Node | None
            for chosen, is_found, child in extended:
                if is_found:
                    listed.append(chosen)
                if child is not None:
                    # A child is large, so sample them as they come (reservoir sampling).
                    children += 1
                    if len(grown) < size:
                        grown.append(child)
                    elif (place := rng.randrange(children)) < size:
                        grown[place] = child
        if listed:
            entries += weight * len(listed)
            # Each example is replaced as often as this level's share of the entries.
            share: float = weight * len(listed) / entries
            examples = [
                rng.choice(listed) if not examples or rng.random() < share else examples[i]
                for i in range(kept)
            ]
        weight *= max(children / size, 1.0)
        level = grown
    return Search(
        nodes, seconds, entries, [Cnf(map(clauses.__getitem__, c)) for c in examples]
    )


def search_tables(n: int) -> tuple[list[Clause], _orderly.Tables]:
    """The clauses and tables of the search on ``n`` variables, as the generator uses them.

    The clauses are numbered in sorted order, so that the search keeps the first CNF of
    each class.
    """
    every: list[Any] = sorted(
        isomorphism._candidates(n, None, None), key=lambda item: sorted_values(item.clause)
    )
    clauses: list[Clause] = [item.clause for item in every]
    tables: _orderly.Tables = _orderly.build_tables(
        n, clauses, [item.falsified for item in every], None, minimally_unsat=True
    )
    return clauses, tables


def table_bytes(n: int) -> int:
    """The memory that the search's tables take on ``n`` variables."""
    tracemalloc.start()
    kept: tuple[list[Clause], _orderly.Tables] = search_tables(n)
    size: int = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    del kept
    return size


def write_entries(examples: list[Cnf], n: int) -> None:
    """Do what the generator does with each CNF that the search finds."""
    clauses: list[Clause]
    tables: _orderly.Tables
    clauses, tables = search_tables(n)
    number: dict[Clause, int] = {clause: i for i, clause in enumerate(clauses)}
    for example in examples:
        chosen: list[int] = sorted(map(number.__getitem__, example))
        first: Cnf = Cnf(map(clauses.__getitem__, chosen))
        json.dumps({"clauses": int_repr(first), "n": _orderly.symmetry_count(tables, chosen)})


def entry_bytes(n: int, found: estimate.Unsat, count: float) -> float:
    """The mean length of a line of ``data/n<n>.jsonl`` with ``count`` entries."""
    m: int = round(found.clauses)
    around: str = (
        f'{{"id":"mu-{n}-{m}-{round(count / 4)}","n":{n},"m":{m},'
        '"clauses":,"automorphisms":1}\n'
    )
    return len(around) + found.characters


def project(
    base: int, target: int, files: list[dict[str, Any]], samples: int, seeds: int
) -> dict[str, Any]:
    """Estimate the size and time of the file for ``target`` variables.

    The sizes assume the ratios that `time_files` measured for ``base`` variables. The
    search and the rewriting of its CNFs are timed on random samples of the search.

    Args:
        base: the number of variables to take the ratios from.
        target: the number of variables to estimate.
        files: the measurements of `time_files`, with ``base`` variables among them.
        samples: the size of each random sample of minimally unsatisfiable CNFs.
        seeds: the number of samples.
    """
    measured: dict[str, Any] = files[base - 1]
    relabelings: int = 2**target * math.factorial(target)
    found: list[estimate.Unsat] = [
        estimate.minimal_unsat(target, samples, seed) for seed in range(seeds)
    ]
    counts: list[float] = [f.count / relabelings for f in found]
    count: float = sum(counts) / seeds
    mean: estimate.Unsat = estimate.Unsat(
        count,
        sum(f.clauses for f in found) / seeds,
        sum(f.characters for f in found) / seeds,
    )
    line: float = entry_bytes(target, mean, count)
    searches: list[Search] = [
        sample_search(target, max(samples // 25, 10), seed) for seed in range(seeds)
    ]
    examples: list[Cnf] = [example for search in searches for example in search.examples]
    # Time to write the entries, without the time to build the tables.
    setup: float = _timed(lambda: write_entries([], target))
    one: float = max(_timed(lambda: write_entries(examples, target)) - setup, 0.0) / len(
        examples
    )
    # Samples of the search are uneven, so take what it costs for each entry that it
    # finds, and multiply by the better estimate of the number of entries.
    per_entry: float = count / sum(search.entries for search in searches)
    return {
        "n": target,
        "entries": count,
        "entries_low": min(counts),
        "entries_high": max(counts),
        "clauses": mean.clauses,
        "bytes": count * line,
        "gzip_bytes": count * line * measured["gzip_bytes"] / measured["bytes"],
        "database_bytes": count * line * database_ratio(base),
        "grown": per_entry * sum(search.nodes for search in searches),
        "search_seconds": per_entry * sum(search.seconds for search in searches),
        "rewrite_seconds": count * one,
        "memory_bytes": table_bytes(target),
        # The search writes each CNF to disk, with 2 bytes for each clause.
        "disk_bytes": count * 2 * mean.clauses,
    }


def scientific(value: float) -> str:
    """Write an estimate with one or two digits, such as ``1.2 × 10¹³``."""
    exponent: int = math.floor(math.log10(value))
    lead: float = round(value / 10**exponent, 1)
    if lead == 10:
        exponent, lead = exponent + 1, 1.0
    return f"{lead:g} × 10<sup>{exponent}</sup>"


def amount(size: float) -> str:
    """Write a number of bytes in the largest unit that keeps it at least 1."""
    units: tuple[str, ...] = ("bytes", "kB", "MB", "GB", "TB", "PB", "EB")
    step: int = 0
    while size >= 1000 and step < len(units) - 1:
        size /= 1000
        step += 1
    unit: str = units[step]
    return f"{size:,.0f} {unit}" if size >= 10 else f"{size:.2g} {unit}"


def duration(seconds: float) -> str:
    """Write a time in seconds, or in years if it is long."""
    if seconds >= YEAR:
        return f"{float(f'{seconds / YEAR:.2g}'):,.0f} years"
    return f"{seconds:.3f} s" if seconds < 1 else f"{seconds:.1f} s"


def tables(runs: list[dict[str, Any]]) -> str:
    """The tables of the benchmarks page."""
    last: dict[str, Any] = runs[-1]
    target: dict[str, Any] = last["estimate"]
    n: int = target["n"]
    out: list[str] = [
        f"Measured on {last['date']} (UTC) with "
        f"normal-form {last['versions']['normal-form']}, "
        f"canonaut {last['versions']['canonaut']} and Python {last['python']}, on one core "
        f"of an {last['processor']}.",
        "",
        "| File | Entries | Time to generate | Size | Compressed |",
        "| --- | --- | --- | --- | --- |",
    ]
    out += [
        f"| `n{f['n']}.jsonl` | {f['entries']:,} | {duration(f['seconds'])} "
        f"| {amount(f['bytes'])} | {amount(f['gzip_bytes'])} |"
        for f in last["files"]
    ]
    out += [
        "",
        f"## Estimate for {n} variables",
        "",
        f"| For `n{n}.jsonl` | Estimate |",
        "| --- | --- |",
        f"| Entries | {scientific(target['entries'])} (samples gave "
        f"{scientific(target['entries_low'])} to {scientific(target['entries_high'])}) |",
        f"| Mean number of clauses | {target['clauses']:.0f} |",
        f"| Size | {amount(target['bytes'])} |",
        f"| Compressed | {amount(target['gzip_bytes'])} |",
        f"| SQLite database | {amount(target['database_bytes'])} |",
        f"| CNFs that the search extends | {scientific(target['grown'])} |",
        f"| Time to search, on one core | {duration(target['search_seconds'])} |",
        f"| Time to write the entries, on one core | {duration(target['rewrite_seconds'])} |",
        f"| Memory for the search | {amount(target['memory_bytes'])} |",
        f"| Temporary disk space for the search | {amount(target['disk_bytes'])} |",
        "",
        "## All runs",
        "",
        "| Date | normal-form | canonaut | "
        + " | ".join(f"`n{f['n']}`" for f in last["files"])
        + " |",
        "| --- | --- | --- |" + " --- |" * len(last["files"]),
    ]
    out += [
        f"| {run['date']} | {run['versions']['normal-form']} "
        f"| {run['versions']['canonaut']} | "
        + " | ".join(duration(f["seconds"]) for f in run["files"])
        + " |"
        for run in reversed(runs)
    ]
    return "\n".join(out) + "\n"


def main(arguments: Sequence[str] | None = None) -> None:
    """Measure, estimate, and write the results and the tables of the docs.

    Args:
        arguments: the command line arguments, or `None` to read them from ``sys.argv``.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="Benchmark.")
    parser.add_argument("--max-n", type=int, default=4, help="largest file to time")
    parser.add_argument("--target", type=int, default=5, help="variables to estimate")
    parser.add_argument("--samples", type=int, default=100_000, help="size of a sample")
    parser.add_argument("--seeds", type=int, default=8, help="number of samples")
    parser.add_argument("--results", type=Path, default=RESULTS)
    parser.add_argument("--tables", type=Path, default=TABLES)
    options: argparse.Namespace = parser.parse_args(arguments)
    files: list[dict[str, Any]] = time_files(options.max_n)
    run: dict[str, Any] = {
        "date": datetime.now(UTC).date().isoformat(),
        "versions": {name: version(name) for name in ("normal-form", "canonaut")},
        "python": platform.python_version(),
        "processor": processor(),
        "files": files,
        "estimate": project(
            options.max_n, options.target, files, options.samples, options.seeds
        ),
    }
    earlier: list[dict[str, Any]] = (
        json.loads(options.results.read_text()) if options.results.exists() else []
    )
    runs: list[dict[str, Any]] = [r for r in earlier if r["versions"] != run["versions"]]
    runs.append(run)
    options.results.parent.mkdir(parents=True, exist_ok=True)
    options.results.write_text(json.dumps(runs, indent=2) + "\n")
    options.tables.write_text(tables(runs))


if __name__ == "__main__":
    main()
