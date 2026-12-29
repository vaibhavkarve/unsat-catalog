"""Run the Python examples of the README and the docs, and check the figures."""

import doctest
import itertools
import json
import re
import runpy
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.test_variable_annotations import unannotated_variables
from unsat_catalog import Catalog, bundle

ROOT: Path = Path(__file__).resolve().parents[1]
PAGES: list[str] = [
    "README.md",
    "docs/computation.md",
    "docs/data.md",
    "docs/examples.md",
    "docs/sdk.md",
    "src/unsat_catalog/__init__.py",
]
CODE_BLOCK: re.Pattern[str] = re.compile(
    r"^```(python|pycon)\n(.*?)^```$", re.DOTALL | re.MULTILINE
)


@pytest.fixture(scope="module")
def database(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return bundle.bundle(ROOT / "data", tmp_path_factory.mktemp("docs"))


def run_doctest(source: str, namespace: dict[str, object], name: str) -> None:
    test: doctest.DocTest = doctest.DocTestParser().get_doctest(
        source, namespace, name, None, None
    )
    report: list[str] = []
    result: doctest.TestResults = doctest.DocTestRunner(
        verbose=False, optionflags=doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE
    ).run(test, out=report.append, clear_globs=False)
    assert result.attempted, f"{name} has no >>> lines"
    assert not result.failed, "".join(report)
    namespace.update(test.globs)  # `get_doctest` runs in a copy of the namespace.


@pytest.mark.parametrize("page", PAGES)
def test_examples_run(page: str, database: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[Catalog] = []

    def local() -> Catalog:
        opened.append(Catalog(database))
        return opened[-1]

    # The examples use the data in the repository instead of a release.
    monkeypatch.setattr(Catalog, "download", local)
    blocks: list[tuple[str, str]] = CODE_BLOCK.findall((ROOT / page).read_text())
    assert blocks
    namespace: dict[str, object] = {"__name__": "docs"}
    for number, (language, block) in enumerate(blocks, start=1):
        name: str = f"<{page}, example {number}>"
        if language == "pycon":
            run_doctest(block, namespace, name)
        else:
            exec(compile(block, name, "exec"), namespace)
    for catalog in opened:
        catalog.close()


@pytest.mark.parametrize("page", PAGES)
def test_example_variables_are_annotated(page: str) -> None:
    parser: doctest.DocTestParser = doctest.DocTestParser()
    source: str = "\n".join(
        block
        if language == "python"
        else "".join(example.source for example in parser.get_examples(block))
        for language, block in CODE_BLOCK.findall((ROOT / page).read_text())
    )
    assert not unannotated_variables(source)


def test_wrong_output_is_reported() -> None:
    with pytest.raises(AssertionError, match="Expected"):
        run_doctest(">>> 1 + 1\n3\n", {}, "<wrong output>")


def test_figures_are_up_to_date() -> None:
    folder: Path = ROOT / "docs" / "assets" / "figures"
    figures: dict[str, Callable[[], str]] = runpy.run_path(str(folder / "generate.py"))[
        "FIGURES"
    ]
    assert {path.stem for path in folder.glob("*.svg")} == set(figures)
    for name, draw in figures.items():
        assert (folder / f"{name}.svg").read_text() == draw(), "run `just figures`"


def test_the_list_of_entries_is_up_to_date() -> None:
    generate: dict = runpy.run_path(str(ROOT / "docs" / "assets" / "figures" / "generate.py"))
    listed: str = (ROOT / "docs" / "assets" / "entries.md").read_text()
    assert listed == generate["entries"](), "run `just figures`"
    assert len(re.findall(r"^\| `mu-", listed, re.MULTILINE)) == 43

    ranges: str = (ROOT / "docs" / "assets" / "id-ranges-4.md").read_text()
    assert ranges == generate["id_ranges"](4), "run `just figures`"
    ids: list[str] = [
        json.loads(line)["id"]
        for line in (ROOT / "data" / "n4.jsonl").read_text().splitlines()
    ]
    # The first and last id of each row are in the data, and the counts add up to all of it.
    assert set(re.findall(r"mu-4-\d+-\d+", ranges)) <= set(ids)
    counted: list[str] = re.findall(r"^\| \d+ \| ([\d,]+) \|", ranges, re.MULTILINE)
    assert sum(int(count.replace(",", "")) for count in counted) == len(ids)
    page: str = (ROOT / "docs" / "entries.md").read_text()
    version: str = (ROOT / "data" / "VERSION").read_text().strip()
    assert f"releases/tag/data-v{version})" in page


def renamed_alike(n: int) -> dict[tuple, set[str]]:
    """Group the ids by graph, by trying every renaming. A check on multihypergraph."""
    groups: dict[tuple, set[str]] = {}
    for line in (ROOT / "data" / f"n{n}.jsonl").read_text().splitlines():
        entry: dict = json.loads(line)
        key: tuple = min(
            tuple(sorted(tuple(sorted(to[abs(v) - 1] for v in c)) for c in entry["clauses"]))
            for to in itertools.permutations(range(n))
        )
        groups.setdefault(key, set()).add(entry["id"])
    return groups


@pytest.mark.parametrize(("n", "count"), [(1, 1), (2, 3), (3, 33)])
def test_each_graph_is_drawn_once(n: int, count: int) -> None:
    generate: dict = runpy.run_path(str(ROOT / "docs" / "assets" / "figures" / "generate.py"))
    found: list[set[str]] = [set(ids) for _, ids in generate["graph_classes"](n)]
    expected: list[set[str]] = list(renamed_alike(n).values())
    assert len(found) == count
    assert sorted(map(sorted, found)) == sorted(map(sorted, expected))


def test_the_graphs_page_is_up_to_date() -> None:
    generate: dict = runpy.run_path(str(ROOT / "docs" / "assets" / "figures" / "generate.py"))
    listed: str = (ROOT / "docs" / "assets" / "graphs.md").read_text()
    assert listed == generate["graphs"](), "run `just figures`"


def test_the_theme_has_normal_forms_colors() -> None:
    # Material silently falls back to its default for a name that it doesn't know.
    config: str = (ROOT / "mkdocs.yml").read_text()
    assert re.findall(r"primary: (\w+ \w+)", config) == ["blue grey"] * 2


def test_versions_in_the_docs() -> None:
    data: str = (ROOT / "data" / "VERSION").read_text().strip()
    code: str = re.findall(r'^version = "(.*)"', (ROOT / "pyproject.toml").read_text(), re.M)[
        0
    ]
    readme: str = (ROOT / "README.md").read_text()
    assert f"badge/data-{data}-" in readme
    assert f"badge/code-{code}-" in readme
    assert f"Data version {data}" in readme  # In the BibTeX entry under "How to cite".
    built: dict[str, str] = json.loads((ROOT / "data" / "versions.json").read_text())
    stated: str = (
        f"Data {data} was generated on {built['generated']} with normal-form "
        f"{built['normal-form']} and canonaut"
    )
    for page in ("README.md", "docs/data.md"):
        assert stated in " ".join((ROOT / page).read_text().split()), page
