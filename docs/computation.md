# How the data is computed

<figure class="fig">
--8<-- "docs/assets/figures/pipeline.svg"
<figcaption><strong>Figure 1. From enumeration to a query.</strong></figcaption>
</figure>

## 1. Enumerate the classes

[normal-form](https://vaibhavkarve.github.io/normal-form/) lists one CNF from each class with
`enumerate_cnfs(n, minimally_unsat=True)`. It adds one clause at a time, and keeps one CNF
of each class at every step. Two facts keep the search small:

- **A clause must be needed.** Each clause of a minimally unsatisfiable CNF is the only
  false clause under some assignment. Adding clauses never gives a clause such an assignment
  back, so a CNF where some clause has none is dropped at once.
- **A model must be ruled out.** A satisfiable CNF can only become unsatisfiable by adding
  a clause that is false under one of its models. So only those clauses are tried.

To tell classes apart, each CNF is turned into a coloured graph, which
[canonaut](https://github.com/um-univie/canonaut) puts into a canonical form. canonaut, by
Manuel Uhlir and Christoph Flamm, is a Rust implementation of the
[nauty](https://pallini.di.uniroma1.it/) algorithm. See normal-form's page on
[isomorphism](https://vaibhavkarve.github.io/normal-form/isomorphism/).

Enumeration needs no SAT solver.

## 2. Pick the first of each class

The CNF that nauty picks depends on its version, and is hard to reproduce. So each class is
rewritten in a form that anyone can compute:

1. Sort the integers of each clause, so that `[2, -1]` becomes `[-1, 2]`.
2. Sort the clauses as lists. So `[-2]` comes before `[-2, 1]`, which comes before `[-1]`.
3. Do this for every renaming and flipping of the variables: $2^n \, n!$ of them.
4. Keep the CNF that comes **first**.

```python
from itertools import permutations, product
from typing import TypeAlias

Clauses: TypeAlias = tuple[tuple[int, ...], ...]


def first_of_class(clauses: Clauses, n: int) -> Clauses:
    """The first CNF among all renamings and flippings of the variables 1 to n."""

    def moved(names: tuple[int, ...], signs: tuple[int, ...]) -> Clauses:
        image: dict[int, int] = {}
        for old, (new, sign) in enumerate(zip(names, signs), start=1):
            image[old], image[-old] = new * sign, -new * sign
        return tuple(sorted(tuple(sorted(image[x] for x in clause)) for clause in clauses))

    return min(
        moved(names, signs)
        for names in permutations(range(1, n + 1))
        for signs in product((1, -1), repeat=n)
    )


assert first_of_class(((1,), (-1, 2), (-2,)), 2) == ((-2,), (-1,), (1, 2))
```

The number of renamings that give the first CNF is also the number of automorphisms.

## 3. Check the result

The tests run on every change, and check the data in several independent ways.

| Check | What it rules out |
| --- | --- |
| MiniSat, through [PySAT](https://pysathq.github.io/), finds each entry unsatisfiable, and satisfiable without any one clause | A wrong entry |
| A separate test with bit masks checks the same | A wrong use of the solver |
| Each entry is the first of its class, and no two are the same | A repeated class |
| A plain search over sets of clauses, for up to 3 variables, finds the same classes | A missing class |
| The disjoint entries give [OEIS A018926](https://oeis.org/A018926) | A missing class, up to 4 variables |
| The saturated entries give the counts of [Peitl and Szeider](results.md#saturated-entries) | A missing class, up to 4 variables |
| The generator, run again, writes the same files | A hand edit |

The [results page](results.md#checks-against-published-counts) explains the two comparisons
with published counts.

## Build it yourself

With [uv](https://docs.astral.sh/uv/) installed:

```shell
git clone https://github.com/vaibhavkarve/unsat-catalogue
cd unsat-catalogue
uv run python scripts/generate.py
uv run python -m unsat_catalogue.bundle data dist
```

## Software

| Software | Used for | Reference |
| --- | --- | --- |
| [normal-form](https://vaibhavkarve.github.io/normal-form/) | Enumeration, and the plots of these pages | |
| [canonaut](https://github.com/um-univie/canonaut) | Telling classes apart | Uhlir and Flamm, [*canonaut*](https://doi.org/10.5281/zenodo.21904399), Zenodo |
| [nauty](https://pallini.di.uniroma1.it/) | The algorithm that canonaut implements | McKay and Piperno, *Practical graph isomorphism, II*, J. Symbolic Comput. 60 (2014) |
| [PySAT](https://pysathq.github.io/) | Checking the entries | Ignatiev, Morgado and Marques-Silva, *PySAT: a Python toolkit for prototyping with SAT oracles*, SAT 2018 |
| [MiniSat](http://minisat.se/) | The solver that PySAT runs | Eén and Sörensson, *An extensible SAT-solver*, SAT 2003 |
| [SQLite](https://sqlite.org/) | The released database | |
| [Hypothesis](https://hypothesis.readthedocs.io/) | Random tests of the canonical form | |
