import json
import runpy
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from unsat_catalog import DATA_VERSION, Catalog, Entry, bundle

ROOT: Path = Path(__file__).resolve().parents[1]
DATA: Path = ROOT / "data"


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A folder laid out like the releases, holding the current data."""
    folder: Path = tmp_path_factory.mktemp("releases")
    bundle.main([str(DATA), str(folder / f"data-v{DATA_VERSION}")])
    # Building again replaces the database.
    bundle.bundle(DATA, folder / f"data-v{DATA_VERSION}")
    return folder


@pytest.fixture
def catalog(releases: Path, tmp_path: Path) -> Iterator[Catalog]:
    with Catalog.download(cache=tmp_path, releases=releases.as_uri()) as found:
        yield found


def test_get(catalog: Catalog) -> None:
    assert catalog.get("mu-1-2-1") == Entry("mu-1-2-1", 1, 2, ((-1,), (1,)), 2)
    assert catalog.get("mu-9-9-9") is None


def test_select(catalog: Catalog) -> None:
    assert len(list(catalog.select())) == 1 + 3 + 39 + 42220
    assert len(list(catalog.select(n=3))) == 39
    assert [e.id for e in catalog.select(n=2, m=4)] == ["mu-2-4-1"]
    assert {e.n for e in catalog.select(m=4)} == {2, 3}


def test_find(catalog: Catalog) -> None:
    entry: Entry | None = catalog.find([[7], [-7, 9], [-9]])
    assert entry is not None
    assert (entry.n, entry.m) == (2, 3)
    assert catalog.find(entry.clauses) == entry


@pytest.mark.parametrize(
    "cnf",
    [
        [[1, 2]],  # Satisfiable.
        [[1], [-1], [2]],  # Not minimal.
        [[1, -1]],  # A tautology.
        [[1, 2, 3, 4, 5]],  # More variables than the catalog covers.
    ],
)
def test_find_nothing(catalog: Catalog, cnf: list[list[int]]) -> None:
    assert catalog.find(cnf) is None


def test_versions(catalog: Catalog) -> None:
    built: dict[str, str] = json.loads((DATA / "versions.json").read_text())
    del built["generated"]
    assert catalog.versions == {**built, "data": DATA_VERSION, "code": "0.3.4"}


def test_a_download_is_kept(
    releases: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    Catalog.download(releases=releases.as_uri()).close()
    # The second time, nothing is fetched.
    Catalog.download(releases="file:///nowhere").close()
    assert (tmp_path / "unsat-catalog" / f"{DATA_VERSION}-unsat-catalog.db").is_file()


def test_a_missing_database(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Catalog(tmp_path / "no.db")


def test_generate_gives_the_files_in_the_repository(tmp_path: Path) -> None:
    main: Callable[[list[str]], None]
    main = runpy.run_path(str(ROOT / "scripts" / "generate.py"))["main"]
    # CI also regenerates the largest file, which takes much longer.
    main(["--max-n", "3", "--max-two-n", "6", "--out", str(tmp_path)])
    for n in (5, 6):
        name: str = f"n{n}-max2lit.jsonl"
        assert (tmp_path / name).read_text() == (DATA / name).read_text()
    for n in (1, 2, 3):
        assert (tmp_path / f"n{n}.jsonl").read_text() == (DATA / f"n{n}.jsonl").read_text()
    assert set(json.loads((tmp_path / "versions.json").read_text())) == {
        "normal-form",
        "canonaut",
        "generated",
    }
