"""Time the generation of ``data/``, and estimate what 5 variables would need.

Run ``just benchmark`` (about 10 minutes). It adds a run to ``benchmarks/results.json``,
in place of an earlier run with the same versions, and rewrites the tables of the docs.
"""

import argparse
import gzip
import json
import math
import platform
import tempfile
import time
import tracemalloc
from collections.abc import Callable, Iterator, Mapping, Sequence
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

import estimate
from generate import lines
from normal_form import isomorphism
from normal_form.cnf import Clause, Cnf, cnf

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


def search_cost(n: int, found: estimate.Irredundant) -> float:
    """The mean time that the search spends on one CNF that it grows.

    normal-form's search adds clauses to a CNF, and puts each result in canonical form.
    This times both, on CNFs sampled from each number of clauses.
    """
    falsified: dict[Any, int] = {
        next(iter(cnf([list(c.literals)]))): c.false_under for c in estimate.candidates(n)
    }
    every: int = (1 << (1 << n)) - 1
    total: float = 0.0
    for count, examples in found.levels:
        seconds: float = 0.0
        for clauses in examples:
            start: float = time.perf_counter()
            # The private function is the very step of the search.
            grown: list[Cnf] = list(
                isomorphism._unsat_extensions(
                    cnf([list(c) for c in clauses]), falsified=falsified, full=every
                )
            )
            for child in grown:
                isomorphism.canonical_form(child)
            seconds += time.perf_counter() - start
        total += count * seconds / len(examples)
    return total / sum(count for count, _ in found.levels)


def bytes_in_memory(found: estimate.Irredundant) -> float:
    """The memory that one CNF of the largest level takes in the search."""
    examples: list[tuple[tuple[int, ...], ...]] = max(found.levels, key=lambda lv: lv[0])[1]
    tracemalloc.start()
    kept: list[Cnf] = [cnf([list(c) for c in clauses]) for clauses in examples]
    size: int = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    return size / len(kept)


def entry_bytes(n: int, found: estimate.Unsat, count: float) -> float:
    """The mean length of a line of ``data/n<n>.jsonl`` with ``count`` entries."""
    m: int = round(found.clauses)
    around: str = (
        f'{{"id":"mu-{n}-{m}-{round(count / 4)}","n":{n},"m":{m},'
        '"clauses":,"automorphisms":1}\n'
    )
    return len(around) + found.characters


def parents(n: int) -> int:
    """How many CNFs normal-form's search grows on ``n`` variables."""
    grown: list[int] = [0]
    step: Callable[..., Any] = isomorphism._unsat_extensions

    def counting(
        cnf_instance: Cnf, falsified: Mapping[Clause, int], full: int
    ) -> Iterator[Cnf]:
        grown[0] += 1
        return step(cnf_instance, falsified, full)

    isomorphism._unsat_extensions = counting  # ty: ignore[invalid-assignment]
    try:
        list(isomorphism.enumerate_cnfs(n, minimally_unsat=True, progress=False))
    finally:
        isomorphism._unsat_extensions = step
    return grown[0]


def project(
    base: int, target: int, files: list[dict[str, Any]], samples: int, seeds: int
) -> dict[str, Any]:
    """Estimate the size and time of the file for ``target`` variables.

    The time of the search for ``base`` variables is measured. It is scaled by how many
    more CNFs the search would grow for ``target`` variables, and by how much longer each
    one takes.

    Args:
        base: the number of variables to calibrate on.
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
    size: int = max(samples // 25, 10)
    low: estimate.Irredundant = estimate.irredundant(base, size, 0)
    high: estimate.Irredundant = estimate.irredundant(target, size, 0)
    totals: list[float] = [
        sum(c for c, _ in found_.levels) / (2**n * math.factorial(n))
        for n, found_ in ((base, low), (target, high))
    ]
    grown: float = parents(base) * totals[1] / totals[0]
    cost: float = search_cost(target, high) / search_cost(base, low)
    one: float = _timed(
        lambda: list(
            isomorphism.first_forms(
                cnf([list(c) for c in clauses]) for _, ex in high.levels[-5:] for clauses in ex
            )
        )
    ) / sum(len(ex) for _, ex in high.levels[-5:])
    search_seconds: float = measured["seconds"] * totals[1] / totals[0] * cost
    largest: float = max(c for c, _ in high.levels) / sum(c for c, _ in high.levels)
    return {
        "n": target,
        "entries": count,
        "entries_low": min(counts),
        "entries_high": max(counts),
        "clauses": mean.clauses,
        "bytes": count * line,
        "gzip_bytes": count * line * measured["gzip_bytes"] / measured["bytes"],
        "database_bytes": count * line * database_ratio(base),
        "grown": grown,
        "search_seconds": search_seconds,
        "rewrite_seconds": count * one,
        "memory_bytes": grown * largest * bytes_in_memory(high),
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
        f"| CNFs that the search grows | {scientific(target['grown'])} |",
        f"| Time to search, on one core | {duration(target['search_seconds'])} |",
        f"| Time to rewrite the entries, on one core | "
        f"{duration(target['rewrite_seconds'])} |",
        f"| Memory for the search | {amount(target['memory_bytes'])} |",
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
