"""Draw the figures of the docs as SVG files, next to this script.

Run it with ``just figures``. The pages include the SVG files inline, so the figures take
their fonts from the site and their colors from ``docs/stylesheets/figures.css``, in light
and in dark mode. Every number in a chart is read from ``data/``. The style follows the
figures of normal-form's docs.

Every figure is 400 units wide, about the width of a phone.
"""

import io
import json
import math
import re
import runpy
from collections import Counter
from collections.abc import Callable, Sequence
from functools import cache, partial
from pathlib import Path
from typing import Any, NamedTuple, TypeAlias

import matplotlib
from multihypergraph.morphisms import isomorphism
from multihypergraph.objects import Graph, graph
from multihypergraph.plotting import Repeats
from multihypergraph.plotting import plot as graph_plot
from normal_form import plotting
from normal_form.cnf import cnf
from normal_form.sat import UnsatCnf

HERE: Path = Path(__file__).resolve().parent
ROOT: Path = HERE.parents[2]
DATA: Path = ROOT / "data"
WIDTH: int = 400
Point: TypeAlias = tuple[float, float]
Clauses: TypeAlias = tuple[tuple[int, ...], ...]


# Data
# ====
class Row(NamedTuple):
    """What the charts need to know about an entry."""

    clauses: Clauses
    automorphisms: int
    saturated: bool


@cache
def rows(n: int) -> list[Row]:
    """The entries with ``n`` variables."""
    lines: list[str] = (DATA / f"n{n}.jsonl").read_text().splitlines()
    return [
        Row(tuple(map(tuple, entry["clauses"])), entry["automorphisms"], entry["saturated"])
        for entry in map(json.loads, lines)
    ]


def assignments_against(clause: Sequence[int], n: int) -> int:
    """The set of assignments that make a clause false, one bit for each."""
    return sum(
        1 << x for x in range(2**n) if all((x >> (abs(v) - 1) & 1) == (v < 0) for v in clause)
    )


def is_disjoint(clauses: Clauses, n: int) -> bool:
    """Whether no assignment makes two clauses false (a *hitting* CNF)."""
    total: int = sum(assignments_against(clause, n).bit_count() for clause in clauses)
    return total == 2**n


def is_regular(clauses: Clauses, n: int) -> bool:
    """Whether every literal is in at least two clauses."""
    counts: Counter[int] = Counter(literal for clause in clauses for literal in clause)
    return all(counts[sign * v] >= 2 for v in range(1, n + 1) for sign in (1, -1))


# Building Blocks
# ===============
def svg(height: int, label: str, *parts: str) -> str:
    """Wrap SVG elements in an ``<svg>`` with a description for screen readers."""
    body: str = "\n".join(parts)
    return (
        f'<svg viewBox="0 0 {WIDTH} {height}" role="img" aria-label="{label}" '
        f'xmlns="http://www.w3.org/2000/svg">\n{body}\n</svg>\n'
    )


def text(x: float, y: float, words: str, css: str = "", anchor: str = "middle") -> str:
    """Draw a line of text that is centered vertically on ``y``."""
    return f'<text x="{x:g}" y="{y + 5:g}" text-anchor="{anchor}" class="{css}">{words}</text>'


def rect(x: float, y: float, width: float, height: float, css: str, radius: int = 6) -> str:
    """Draw a rectangle with rounded corners."""
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" '
        f'rx="{radius}" class="{css}"/>'
    )


def path(points: Sequence[Point], css: str = "edge") -> str:
    """Draw straight lines from each point to the next."""
    steps: str = " L".join(f"{x:g} {y:g}" for x, y in points)
    return f'<path d="M{steps}" class="{css}"/>'


def arrow(*points: Point) -> str:
    """Draw straight lines through the points, with a solid arrowhead at the last one."""
    before: Point
    end: Point
    *_, before, end = points
    angle: float = math.atan2(end[1] - before[1], end[0] - before[0])
    corners: list[str] = [
        f"{end[0] - 9 * math.cos(angle + turn):.1f} {end[1] - 9 * math.sin(angle + turn):.1f}"
        for turn in (0.42, -0.42)
    ]
    neck: Point = (end[0] - 7 * math.cos(angle), end[1] - 7 * math.sin(angle))
    head: str = f"M{end[0]:g} {end[1]:g} L{corners[0]} L{corners[1]} Z"
    return path([*points[:-1], neck]) + f'<path d="{head}" class="head"/>'


Glyphs: TypeAlias = dict[str, tuple[int, str]]
GLYPHS: Glyphs = {
    symbol: (width, outline)
    for symbol, (width, outline) in json.loads((HERE / "tex-glyphs.json").read_text())[
        "regular"
    ].items()
}
SYMBOLS: dict[str, str] = {"|": "∨", "&": "∧", "-": "¬"}


def formula(x: float, y: float, symbols: str, css: str = "") -> str:
    """Draw a formula centered on ``(x, y)`` in TeX's font.

    ``|`` stands for "or", ``&`` for "and" and ``-`` for "not".
    """
    placed: list[str] = []
    at: float = 0
    for symbol in symbols:
        width: int
        outline: str
        width, outline = GLYPHS[SYMBOLS.get(symbol, symbol)]
        space: int = 222 if symbol in "|&" else 0
        placed.append(f'<path d="{outline}" transform="translate({at + space:g} 0)"/>')
        at += width + 2 * space
    scale: float = 17 / 1000
    return (
        f'<g transform="translate({x - at * scale / 2:.1f} {y + 333 * scale:.1f}) '
        f'scale({scale:g} -{scale:g})" class="math {css}">{"".join(placed)}</g>'
    )


def written(clauses: Sequence[Sequence[int]]) -> str:
    """A CNF as the symbols that `formula` draws."""
    return "&".join(
        "(" + "|".join(f"-{-v}" if v < 0 else str(v) for v in clause) + ")"
        for clause in clauses
    )


def step(y: float, title: str, note: str, css: str = "node", x: float = 200) -> str:
    """Draw a step of a flowchart: a box with a title and a smaller note."""
    ink: str = "on" if css == "blue" else ""
    return (
        rect(x - 150, y - 27, 300, 54, css)
        + text(x, y - 10, title, f"bold {ink}")
        + text(x, y + 11, note, f"small {ink or 'muted'}")
    )


# Diagrams
# ========
def anatomy() -> str:
    """Name the fields of an entry."""
    fields: list[tuple[str, str, str]] = [
        ("id", '"mu-2-3-1"', "variables, clauses, number"),
        ("n", "2", "variables"),
        ("m", "3", "clauses"),
        ("clauses", "[[-2],[-1],[1,2]]", "the CNF"),
        ("automorphisms", "2", "renamings that keep it"),
        ("saturated", "true", "no clause can grow"),
    ]
    parts: list[str] = []
    for i, (name, value, meaning) in enumerate(fields):
        y: int = 26 + 58 * i
        parts += [
            rect(1, y - 24, 180, 48, "node"),
            text(12, y - 9, name, "code muted", "start"),
            text(12, y + 11, value, "code bold", "start"),
            arrow((186, y), (214, y)),
        ]
        if name == "clauses":
            parts += [
                formula(306, y - 9, written([[-2], [-1], [1, 2]])),
                text(306, y + 14, meaning, "small muted"),
            ]
        else:
            parts.append(text(224, y, meaning, "", "start"))
    return svg(
        344,
        "The fields of an entry: id, the number of variables n, the number of clauses m, "
        "the clauses, the number of automorphisms, and whether it is saturated.",
        *parts,
    )


def classes() -> str:
    """Show that flipping variables gives CNFs that share one entry."""
    examples: list[tuple[str, list[list[int]]]] = [
        ("Flip 2", [[-2, 1], [-1], [2]]),
        ("Flip 1", [[-2], [1], [-1, 2]]),
        ("Flip both", [[-2, -1], [1], [2]]),
    ]
    parts: list[str] = []
    for i, (title, clauses) in enumerate(examples):
        y: int = 28 + 66 * i
        parts += [
            text(100, y - 16, title, "small muted"),
            rect(10, y - 4, 180, 34, "node"),
            formula(100, y + 13, written(clauses)),
            path([(190, y + 13), (206, y + 13), (206, 222)]),
        ]
    parts += [
        arrow((206, 222), (206, 248)),
        rect(80, 252, 252, 66, "result"),
        text(206, 269, "The entry mu-2-3-1", "bold"),
        formula(206, 298, written([[-2], [-1], [1, 2]])),
    ]
    return svg(
        322,
        "Three CNFs that differ only by flipping variables all belong to the entry mu-2-3-1.",
        *parts,
    )


def pipeline() -> str:
    """Show how the data is computed, checked and published."""
    return svg(
        381,
        "normal-form lists the first CNF of each class, which is saved as JSON Lines. Tests "
        "check every entry. A release packs the files into a SQLite database, which the "
        "Python package reads.",
        step(28, "List the first CNF of each class", "normal-form"),
        arrow((200, 55), (200, 80)),
        step(109, "data/n1.jsonl … n4.jsonl", "one entry per line, kept in git", "blue"),
        arrow((200, 136), (200, 161)),
        step(190, "Check every entry", "PySAT's MiniSat, and published counts"),
        arrow((200, 217), (200, 242)),
        step(271, "Release the data", "unsat-catalog.db.gz (SQLite)"),
        arrow((200, 298), (200, 323)),
        step(352, "Query it", "Python package, sqlite3, any language"),
    )


def schema() -> str:
    """Draw the tables of the database."""

    def table(y: int, name: str, columns: Sequence[tuple[str, str]]) -> str:
        parts: list[str] = [
            rect(20, y, 360, 34 + 28 * len(columns), "node"),
            rect(20, y, 360, 30, "blue"),
            text(200, y + 15, name, "bold on code"),
        ]
        for i, (column, note) in enumerate(columns):
            at: int = y + 48 + 28 * i
            parts += [
                text(34, at, column, "code", "start"),
                text(366, at, note, "small muted", "end"),
            ]
        return "".join(parts)

    return svg(
        640,
        "The database has a table entries, with id, n, m, clauses, automorphisms and "
        "saturated, a table graphs, with id, n, m, edges, cnfs, saturated_cnfs, minimal, "
        "saturated and witness_saturated, and a table meta with name and value.",
        table(
            2,
            "entries",
            [
                ("id", "text, primary key"),
                ("n", "integer, indexed with m"),
                ("m", "integer"),
                ("clauses", "JSON text, unique"),
                ("automorphisms", "integer"),
                ("saturated", "0 or 1"),
            ],
        ),
        table(
            232,
            "graphs",
            [
                ("id", "text, primary key"),
                ("n", "integer, indexed with m"),
                ("m", "integer"),
                ("edges", "JSON text"),
                ("cnfs", "integer"),
                ("saturated_cnfs", "integer"),
                ("minimal", "0 or 1"),
                ("saturated", "0 or 1"),
                ("witness_saturated", "0 or 1"),
            ],
        ),
        table(546, "meta", [("name", "data, code, …"), ("value", "a version")]),
    )


# Charts
# ======
def bars(
    label: str,
    heading: str,
    data: Sequence[tuple[str, float, str]],
    *,
    fill: str = "blue",
) -> str:
    """Draw one horizontal bar for each ``(name, size from 0 to 1, value)``."""
    parts: list[str] = [text(1, 12, heading, "small muted", "start")]
    for i, (name, size, value) in enumerate(data):
        y: int = 30 + 26 * i
        parts += [
            text(78, y + 9, name, "small", "end"),
            rect(86, y, max(250 * size, 2), 18, fill, 2),
            text(92 + max(250 * size, 2), y + 9, value, "small", "start"),
        ]
    return svg(34 + 26 * len(data), label, *parts)


def by_clauses(n: int) -> str:
    """Chart how many entries with ``n`` variables have each number of clauses."""
    counts: Counter[int] = Counter(len(row.clauses) for row in rows(n))
    most: int = max(counts.values())
    return bars(
        f"Bar chart of the number of entries with {n} variables for each number of clauses.",
        f"Entries with {n} variables, by number of clauses",
        [(f"{m} clauses", count / most, f"{count:,}") for m, count in sorted(counts.items())],
    )


def growth() -> str:
    """Chart the number of entries for each number of variables, on a log scale."""
    counts: dict[int, int] = {n: len(rows(n)) for n in (1, 2, 3, 4)}
    top: float = math.log10(max(counts.values()))
    return bars(
        "Bar chart, on a log scale, of the number of entries for 1 to 4 variables: "
        + ", ".join(f"{count:,}" for count in counts.values())
        + ".",
        "Entries, on a log scale",
        [(f"n = {n}", math.log10(c) / top, f"{c:,}") for n, c in counts.items()],
    )


def timings() -> str:
    """Chart the time to generate each file, and the estimate for one more variable."""
    run: dict = json.loads((DATA.parent / "benchmarks" / "results.json").read_text())[-1]
    seconds: dict[int, float] = {f["n"]: f["seconds"] for f in run["files"]}
    estimate: float = sum(run["estimate"][k] for k in ("search_seconds", "rewrite_seconds"))
    floor: float = math.log10(min(seconds.values())) - 0.3
    top: float = math.log10(estimate) - floor
    years: str = f"{float(f'{estimate / (365.25 * 24 * 3600):.2g}'):,.0f} years"
    values: list[tuple[str, float, str]] = [
        (f"n = {n}", (math.log10(s) - floor) / top, f"{s:.3f} s" if s < 1 else f"{s:.0f} s")
        for n, s in seconds.items()
    ]
    n: int = run["estimate"]["n"]
    values.append((f"n = {n}", 1.0, f"about {years}"))
    # The bars leave room for the long label of the last one.
    values = [(name, size * 0.72, value) for name, size, value in values]
    return bars(
        "Bar chart, on a log scale, of the time to generate each file: "
        + ", ".join(f"{name}: {value}" for name, _, value in values)
        + ".",
        "Time to generate, on a log scale (last is an estimate)",
        values,
    )


def symmetries() -> str:
    """Chart how many symmetries the entries with 4 variables have."""
    counts: Counter[int] = Counter(row.automorphisms for row in rows(4))
    top: float = math.log10(max(counts.values()))
    return bars(
        "Bar chart, on a log scale, of how many entries with 4 variables have each number "
        "of automorphisms. Most have only 1.",
        "Entries with 4 variables, by automorphisms (log scale)",
        [
            (str(size), math.log10(count) / top, f"{count:,}")
            for size, count in sorted(counts.items())
        ],
        fill="teal",
    )


def families() -> str:
    """Compare the number of saturated and of disjoint entries with all entries."""
    kinds: list[tuple[str, str, Callable[[Row, int], bool]]] = [
        ("all", "blue", lambda row, n: True),
        ("saturated", "orange", lambda row, n: row.saturated),
        ("disjoint", "teal", lambda row, n: is_disjoint(row.clauses, n)),
    ]
    top: float = math.log10(len(rows(4)))
    parts: list[str] = [
        text(1, 12, "Entries in each family, on a log scale", "small muted", "start")
    ]
    y: int = 30
    for n in (2, 3, 4):
        parts.append(text(1, y + 9, f"n = {n}", "small bold", "start"))
        y += 24
        for name, fill, test in kinds:
            count: int = sum(test(row, n) for row in rows(n))
            size: float = max(250 * math.log10(count) / top, 3)
            parts += [
                text(78, y + 9, name, "small", "end"),
                rect(86, y, size, 18, fill, 2),
                text(92 + size, y + 9, f"{count:,}", "small", "start"),
            ]
            y += 24
        y += 8
    return svg(
        y,
        "Bar chart of all, saturated and disjoint entries for 2, 3 and 4 variables.",
        *parts,
    )


# Plots
# =====
# These figures are the output of `normal_form.plotting`. Only their colors change, to
# those of the page, so that they work in dark mode too. Every CNF here is unsatisfiable,
# and its unsatisfiable core is highlighted.
PLOT_COLORS: dict[str, str] = {
    plotting.ON: "on",
    plotting.INK: "ink",
    plotting.MUTED: "muted",
    plotting.EDGE: "edge",
    plotting.GRID: "grid",
    plotting.TEAL: "teal",
    plotting.RED: "bad",
    plotting.RED_TINT: "bad-tint",
}
PLOT_SCALE: float = 0.065
"""The size of a plot's units in rem, so that every plot of a page has the same scale."""
PLOTTED: list[tuple[int, int]] = [(1, 0), (2, 0), (2, 1), (2, 2), (3, 0), (3, 38)]
"""The ``(variables, position in the file)`` of each plotted entry."""


def plot(n: int, position: int) -> str:
    """Draw an entry as an ``<svg>`` that takes its colors from the page."""
    clauses: Clauses = rows(n)[position].clauses
    example: UnsatCnf = UnsatCnf(cnf(clauses))
    file: io.StringIO = io.StringIO()
    with matplotlib.rc_context({"svg.hashsalt": "unsat-catalog"}):
        plotting.plot_matrix(cnf(clauses), example).savefig(
            file, format="svg", transparent=True, metadata={"Date": None}
        )
    drawing: str = re.sub(
        r"<metadata>.*?</metadata>|<style.*?</style>|<!--.*?-->",
        "",
        file.getvalue(),
        flags=re.DOTALL,
    )
    drawing = re.sub(
        r"#[0-9a-f]{6}(?=[;\"])",
        lambda color: f"var(--fig-{PLOT_COLORS[color.group()]})",
        drawing,
    )
    view_box: str = re.findall(r'viewBox="[^"]*"', drawing)[0]
    width: float = PLOT_SCALE * float(view_box.split()[2])
    body: str = drawing[drawing.index(">", drawing.index("<svg")) + 1 :]
    lines: str = "\n".join(filter(None, map(str.strip, body.splitlines())))
    label: str = (
        "A grid with a row for each clause and a column for each variable, a, b and so "
        f"on. All {len(clauses)} clauses are highlighted: together they are unsatisfiable."
    )
    return (
        f'<svg {view_box} style="width: {width:.1f}rem" role="img" aria-label="{label}" '
        'stroke-linejoin="round" xmlns="http://www.w3.org/2000/svg" '
        f'xmlns:xlink="http://www.w3.org/1999/xlink">\n{lines}\n'
    )


# Listing
# =======
def formula_latex(clauses: Clauses) -> str:
    """Write a CNF in LaTeX, one formula for each clause so that a long CNF can wrap."""
    written: list[str] = [
        r" \vee ".join(rf"\neg {-x}" if x < 0 else str(x) for x in clause)
        for clause in clauses
    ]
    return " ".join(
        rf"$\wedge\,({clause})$" if i else f"$({clause})$" for i, clause in enumerate(written)
    )


def id_ranges(n: int) -> str:
    """A table of how many entries with ``n`` variables have each number of clauses.

    The entries are numbered from 1 for each number of clauses, so the first and the last
    id of a row tell which ids exist.
    """
    counts: Counter[int] = Counter(len(row.clauses) for row in rows(n))
    out: list[str] = ["| Clauses | Entries | Ids |", "| --- | --- | --- |"]
    for m, count in sorted(counts.items()):
        first: str = f"`mu-{n}-{m}-1`"
        ids: str = first if count == 1 else f"{first} to `mu-{n}-{m}-{count}`"
        out.append(f"| {m} | {count:,} | {ids} |")
    return "\n".join(out) + "\n"


def short_clauses(results: Path) -> str:
    """A table of the entries whose clauses have at most 3 literals, from ``results``."""
    data: dict[str, Any] = json.loads(results.read_text())
    out: list[str] = ["| Variables | Entries | All entries |", "| --- | --- | --- |"]
    for row in data["rows"]:
        n: int = row["n"]
        total: str = f"{len(rows(n)):,}" if n <= 4 else "about 10<sup>13</sup>"
        out.append(f"| {n} | {sum(row['by_clauses'].values()):,} | {total} |")
    by_m: dict[str, int] = data["rows"][-1]["by_clauses"]
    largest: int = data["rows"][-1]["n"]
    out += [
        "",
        f"The entries with {largest} variables, by number of clauses:",
        "",
        "| Clauses | Entries |",
        "| --- | --- |",
        *(f"| {m} | {count:,} |" for m, count in by_m.items()),
    ]
    return "\n".join(out) + "\n"


def mu_counts(results: Path, largest: int = 10) -> str:
    """A table of the entries for each number of variables and each limit on clauses.

    Args:
        results: the file with the counts for clauses of at most 3 literals.
        largest: the most variables to have a row for.
    """
    script: Path = ROOT / "scripts" / "count_two.py"
    two: Callable[[int], Counter[int]] = runpy.run_path(str(script))["count"]
    three: dict[int, int] = {
        row["n"]: sum(row["by_clauses"].values())
        for row in json.loads(results.read_text())["rows"]
    }
    runs: list[dict[str, Any]] = json.loads((ROOT / "benchmarks" / "results.json").read_text())
    estimate: dict[str, Any] = runs[-1]["estimate"]
    out: list[str] = [
        "| Variables | At most 2 literals | At most 3 literals | Any length |",
        "| --- | --- | --- | --- |",
    ]
    for n in range(1, largest + 1):
        short: str = f"{three[n]:,}" if n in three else "not known"
        every: str = f"{len(rows(n)):,}" if n <= 4 else "not known"
        if n == estimate["n"]:
            exponent: int = math.floor(math.log10(estimate["entries"]))
            leading: int = round(estimate["entries"] / 10**exponent)
            every = f"*estimate: {leading} × 10<sup>{exponent}</sup>*"
        out.append(f"| {n} | {two(n).total():,} | {short} | {every} |")
    return "\n".join(out) + "\n"


def entries() -> str:
    """A table of every entry with up to 3 variables, as Markdown."""
    out: list[str] = []
    for n in (1, 2, 3):
        many: str = "variable" if n == 1 else "variables"
        out += [f"## {n} {many}", "", "| Id | CNF | Clauses | Automorphisms |"]
        out += ["| --- | --- | --- | --- |"]
        numbers: Counter[int] = Counter()
        for row in rows(n):
            m: int = len(row.clauses)
            numbers[m] += 1
            out.append(
                f"| `mu-{n}-{m}-{numbers[m]}` | {formula_latex(row.clauses)} | {m} "
                f"| {row.automorphisms} |"
            )
        out.append("")
    return "\n".join(out)


# Graphs
# ======
def graph_of(clauses: Clauses) -> Graph[str]:
    """The graph of a CNF: each clause without its negations is an edge.

    This is the map π of GraphSAT, for a CNF without tautologies such as every entry.
    """
    # Vertices that are characters are listed as `12`, and numbers would be `(1,2)`.
    return graph([[str(abs(literal)) for literal in clause] for clause in clauses])


def graph_classes(n: int) -> list[tuple[Graph[str], list[str]]]:
    """Group the entries with ``n`` variables by their graphs, up to isomorphism.

    Return the graph of the first entry of each group with the ids of the group, ordered
    by number of edges and then by the id of the first entry.
    """
    classes: list[tuple[Graph[str], list[str]]] = []
    numbers: Counter[int] = Counter()
    for row in rows(n):
        m: int = len(row.clauses)
        numbers[m] += 1
        entry: str = f"mu-{n}-{m}-{numbers[m]}"
        g: Graph[str] = graph_of(row.clauses)
        for representative, ids in classes:
            if isomorphism(g, representative):
                ids.append(entry)
                break
        else:
            classes.append((g, [entry]))
    return classes


def graphs() -> str:
    """The graph of every entry with up to 3 variables, each graph once, as HTML."""
    out: list[str] = []
    for n in (1, 2, 3):
        classes: list[tuple[Graph[str], list[str]]] = graph_classes(n)
        entries_: str = "1 entry" if len(rows(n)) == 1 else f"{len(rows(n))} entries"
        many: str = "variable" if n == 1 else "variables"
        drawn: str = "1 graph" if len(classes) == 1 else f"{len(classes)} graphs"
        out += [f"## {n} {many}", "", f"{entries_}, {drawn}.", ""]
        out.append('<div class="graphs">')
        for g, ids in classes:
            names: str = " ".join(f"<code>{entry}</code>" for entry in ids)
            picture: str = graph_plot(g, repeats=Repeats.LABELED).svg.strip()
            out.append(f"<figure>{picture}<figcaption>{names}</figcaption></figure>")
        out += ["</div>", ""]
    return "\n".join(out)


FIGURES: dict[str, Callable[[], str]] = {
    "anatomy": anatomy,
    "classes": classes,
    "pipeline": pipeline,
    "schema": schema,
    "growth": growth,
    "timings": timings,
    "by-clauses-3": partial(by_clauses, 3),
    "by-clauses-4": partial(by_clauses, 4),
    "symmetries": symmetries,
    "families": families,
    **{f"plot-{n}-{i}": partial(plot, n, i) for n, i in PLOTTED},
}
"""The function that draws each figure, by file name."""


if __name__ == "__main__":
    for figure_name, draw in FIGURES.items():
        (HERE / f"{figure_name}.svg").write_text(draw())
    (HERE.parent / "entries.md").write_text(entries())
    (HERE.parent / "graphs.md").write_text(graphs())
    (HERE.parent / "id-ranges-4.md").write_text(id_ranges(4))
    (HERE.parent / "mu-counts.md").write_text(
        mu_counts(ROOT / "benchmarks" / "short-clauses.json")
    )
    (HERE.parent / "short-clauses.md").write_text(
        short_clauses(ROOT / "benchmarks" / "short-clauses.json")
    )
