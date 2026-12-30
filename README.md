<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://github.com/vaibhavkarve/unsat-catalog/raw/main/docs/assets/brand/banner-dark.svg">
    <img src="https://github.com/vaibhavkarve/unsat-catalog/raw/main/docs/assets/brand/banner-light.svg" width="640" alt="unsat-catalog: small minimally unsatisfiable CNFs">
  </picture>
</h1>

<!-- --8<-- [start:docs] -->
<p>
  <a href="https://github.com/vaibhavkarve/unsat-catalog/releases"><img src="https://img.shields.io/badge/data-0.0.5-e8702a" alt="Data version 0.0.5"></a>
  <a href="https://github.com/vaibhavkarve/unsat-catalog/releases"><img src="https://img.shields.io/badge/code-0.4.0-2a9d8f" alt="Code version 0.4.0"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-3a7bd5" alt="Python 3.11 and newer">
  <a href="https://github.com/vaibhavkarve/unsat-catalog/actions/workflows/ci.yml"><img src="https://github.com/vaibhavkarve/unsat-catalog/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
  <a href="https://github.com/vaibhavkarve/unsat-catalog/actions/workflows/ci.yml"><img src="https://img.shields.io/badge/coverage-100%25-2a9d8f" alt="Test coverage: 100%"></a>
  <a href="https://vaibhavkarve.github.io/unsat-catalog/"><img src="https://img.shields.io/badge/docs-mkdocs-3a7bd5" alt="Documentation"></a>
  <br>
  <a href="https://github.com/vaibhavkarve/unsat-catalog/blob/main/LICENSE"><img src="https://img.shields.io/badge/code%20license-GPL--3.0--or--later-6c5ce7" alt="Code license: GPL-3.0-or-later"></a>
  <a href="https://github.com/vaibhavkarve/unsat-catalog/blob/main/data/LICENSE"><img src="https://img.shields.io/badge/data%20license-CC%20BY%204.0-6c5ce7" alt="Data license: CC BY 4.0"></a>
  <a href="https://peps.python.org/pep-0561/"><img src="https://img.shields.io/badge/types-typed-2a9d8f" alt="Typed (PEP 561)"></a>
  <a href="https://github.com/astral-sh/ty"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ty/main/assets/badge/v0.json" alt="Checked with ty"></a>
  <a href="https://github.com/astral-sh/ruff"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json" alt="Linted with Ruff"></a>
  <a href="https://github.com/astral-sh/uv"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json" alt="Managed with uv"></a>
  <a href="https://0rwx.com/"><img src="https://github.com/vaibhavkarve/unsat-catalog/raw/main/docs/assets/ai-w.png" width="20" height="20" alt="AI:W, AI collaboration"></a>
</p>

This is a catalog of small **minimally unsatisfiable** CNFs. No assignment satisfies such a
CNF. If you remove any one clause, some assignment satisfies the remaining clauses. Every
unsatisfiable CNF contains a minimally unsatisfiable CNF among its clauses.

The catalog lists all of those with up to 4 variables, and some of those with 5. Some CNFs differ only in the names of
their variables, or in which variables are negated. The catalog keeps one of them.

| Variables | CNFs |
| --- | --- |
| 1 | 1 |
| 2 | 3 |
| 3 | 39 |
| 4 | 42,220 |
| 5, with at most 3 literals in each clause | 5,669,260 |

The 5-variable entries are
[a separate download](https://vaibhavkarve.github.io/unsat-catalog/data/#five-variables),
and the Python package does not read them.

The CNFs with 5 to 8 variables and clauses of at most 2 literals are in
[their own files](https://vaibhavkarve.github.io/unsat-catalog/data/#at-most-2-literals).
The Python package does not read them either.

Brought to you by [Vaibhav Karve](https://vaibhavkarve.github.io) and
[Anil N. Hirani](https://faculty.math.illinois.edu/~hirani/), Department of Mathematics,
University of Illinois at Urbana-Champaign.

The CNFs are computed using [normal-form](https://vaibhavkarve.github.io/normal-form/). Every
entry is checked with [MiniSat](http://minisat.se/) through
[PySAT](https://pysathq.github.io/). The code and the
documentation were written with AI, under the authors' direction.

The catalog also says which CNFs are
[saturated](https://vaibhavkarve.github.io/unsat-catalog/data/#saturated-cnfs), and it lists their
[graphs](https://vaibhavkarve.github.io/unsat-catalog/data/#graphs).

Each CNF has an id, such as `mu-2-3-1`: it has 2 variables and 3 clauses, and is number 1
of that size. **MU** is short for *minimally unsatisfiable*, a standard abbreviation in
research on SAT. The form of the id is this catalog's own.

Data 0.0.5 was generated on 2026-12-30 with normal-form 0.7.18 and canonaut
1.4.0. The graphs use multihypergraph 0.2.5.

## Quick start

The package needs only Python's standard library.

```shell
pip install git+https://github.com/vaibhavkarve/unsat-catalog
```

```pycon
>>> from unsat_catalog import Catalog, Entry
>>> catalog: Catalog = Catalog.download()
>>> catalog.get("mu-2-3-1")
Entry(id='mu-2-3-1', n=2, m=3, clauses=((-2,), (-1,), (1, 2)), automorphisms=2, saturated=False)
>>> list(catalog.select(n=3, m=4))  # 10 entries, shortened here
[Entry(id='mu-3-4-1', n=3, m=4, clauses=((-3,), (-2,), (-1,), (1, 2, 3)), automorphisms=6, saturated=False),
 Entry(id='mu-3-4-2', n=3, m=4, clauses=((-3,), (-2,), (-1, 2), (1, 2, 3)), automorphisms=1, saturated=False),
 ...]
>>> catalog.find([[7], [-7, 9], [-9]])
Entry(id='mu-2-3-1', n=2, m=3, clauses=((-2,), (-1,), (1, 2)), automorphisms=2, saturated=False)

```

You don't need Python to use the data: [`data/`](https://github.com/vaibhavkarve/unsat-catalog/tree/main/data)
has [JSON Lines](https://jsonlines.org/) files, and each
[release](https://github.com/vaibhavkarve/unsat-catalog/releases) has a SQLite database.

## Documentation

The [documentation site](https://vaibhavkarve.github.io/unsat-catalog/) explains
[what the data is for](https://vaibhavkarve.github.io/unsat-catalog/overview/),
[how it is structured](https://vaibhavkarve.github.io/unsat-catalog/data/),
[how to use the package](https://vaibhavkarve.github.io/unsat-catalog/sdk/),
[how it was computed](https://vaibhavkarve.github.io/unsat-catalog/computation/),
[questions it can answer](https://vaibhavkarve.github.io/unsat-catalog/examples/) and
[the results](https://vaibhavkarve.github.io/unsat-catalog/results/).

## How to cite

```bibtex
@misc{unsat-catalog,
  author = {Karve, Vaibhav and Hirani, Anil N.},
  title  = {unsat-catalog: a catalog of small minimally unsatisfiable {CNFs}},
  year   = {2026},
  note   = {Data version 0.0.5},
  url    = {https://github.com/vaibhavkarve/unsat-catalog}
}
```

## Versions and licenses

The data and the code have their own versions. While the data is at 0.0, an `id` may still
change. The code is under
[GPL-3.0-or-later](https://github.com/vaibhavkarve/unsat-catalog/blob/main/LICENSE). The
data is under [CC BY 4.0](https://github.com/vaibhavkarve/unsat-catalog/blob/main/data/LICENSE).
<!-- --8<-- [end:docs] -->
