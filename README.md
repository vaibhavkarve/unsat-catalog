# unsat-catalogue

A catalogue of small **minimally unsatisfiable** CNFs: no assignment satisfies them, but
removing any one clause makes them satisfiable. Every unsatisfiable CNF contains one.

The catalogue has one CNF for all those that differ only by renaming variables and flipping
their signs.

| Variables | CNFs |
| --- | --- |
| 1 | 1 |
| 2 | 3 |
| 3 | 39 |
| 4 | 42,220 |

## Get the data

- **As text:** [`data/`](data) has one [JSON Lines](https://jsonlines.org/) file per number of
  variables.
- **As a database:** each [data release](https://github.com/vaibhavkarve/unsat-catalogue/releases)
  has `unsat-catalogue.db.gz`, a gzipped SQLite database.

One line looks like this. A negative number is a negated variable.

```json
{"id":"mu-2-3-1","n":2,"m":3,"clauses":[[-2],[-1],[1,2]],"automorphisms":2}
```

| Field | Meaning |
| --- | --- |
| `id` | `mu-<variables>-<clauses>-<number>` |
| `n` | The number of variables |
| `m` | The number of clauses |
| `clauses` | The CNF |
| `automorphisms` | How many renamings and flips leave the CNF unchanged |

The database has the same fields in the table `entries`, with `clauses` as JSON without
spaces. The table `meta` has the versions.

```shell
sqlite3 unsat-catalogue.db "SELECT id, clauses FROM entries WHERE n = 3 AND m = 4"
```

## Which CNF stands for a class

Sort the numbers in each clause, then sort the clauses as lists. Of all the renamings and
flips of a CNF, the catalogue holds the one that comes first. So you can find your own CNF
in it from any language: try every renaming and flip, keep the first, and look it up.

## Python

The package needs only the standard library.

```shell
pip install git+https://github.com/vaibhavkarve/unsat-catalogue
```

```python
from unsat_catalogue import Catalogue

with Catalogue.download() as catalogue:
    print(catalogue.get("mu-2-3-1"))
    print(len(list(catalogue.select(n=3, m=4))))
    print(catalogue.find([[7], [-7, 9], [-9]]))
```

## Versions

The data and the code have their own versions. Data releases are tagged `data-v0.0.1`, and
code releases `v0.1.0`. While the data is at 0.0, an `id` may still change.

## How it is built

[`scripts/generate.py`](scripts/generate.py) lists the CNFs with
[normal-form](https://github.com/vaibhavkarve/normal-form), and writes each in the order
above. To build it again, install [uv](https://docs.astral.sh/uv/) and run
`uv run python scripts/generate.py`.

## Licence

The code is under [GPL-3.0-or-later](LICENSE). The data is under
[CC BY 4.0](data/LICENSE).
