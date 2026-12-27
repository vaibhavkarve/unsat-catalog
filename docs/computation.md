# How the data is computed

<figure class="fig">
--8<-- "docs/assets/figures/pipeline.svg"
<figcaption><strong>Figure 1. From enumeration to a query.</strong></figcaption>
</figure>

## 1. Enumerate the classes

[normal-form](https://vaibhavkarve.github.io/normal-form/) lists one CNF from each class with
`enumerate_cnfs(n, minimally_unsat=True)`. It starts with no clauses and adds one clause at a
time. At every step it keeps only one CNF from each class.

Trying every clause at every step would take too long, so two rules skip most of them.

### Rule 1: every clause must stay needed

In a minimally unsatisfiable CNF, every clause is needed. This means that for each clause,
some assignment makes that clause false and all the other clauses true. We call such an
assignment the clause's *own assignment*.

For example, take the CNF with the single clause $(1 \vee 2)$. The assignment with 1 false
and 2 false is the clause's own assignment. Now add the clause $(1)$. The same assignment
makes $(1)$ false too, so the assignment no longer belongs to $(1 \vee 2)$ alone. Every
other assignment makes $(1 \vee 2)$ true. So $(1 \vee 2)$ has no own assignment left.

Adding further clauses can't help: the two clauses $(1)$ and $(1 \vee 2)$ will still be false
together. So whenever a clause has no own assignment, the search throws the CNF away.

### Rule 2: every new clause must make progress

The goal is a CNF that no assignment satisfies. If some assignment still satisfies the CNF,
then a later clause must make that assignment false. So the search picks one satisfying
assignment, and adds only clauses that are false under that assignment.

For example, take $(\neg 1) \wedge (\neg 2)$. The only satisfying assignment has 1 false
and 2 false. Three clauses are false under this assignment: $(1)$, $(2)$ and $(1 \vee 2)$.
The search tries only these three.

- If the search adds $(1)$, then $(\neg 2)$ is left with no own assignment. Rule 1 throws
  this CNF away.
- If the search adds $(2)$, then $(\neg 1)$ is left with no own assignment. Rule 1 throws
  this CNF away too.
- If the search adds $(1 \vee 2)$, then no assignment satisfies the CNF, and every clause
  still has its own assignment.

The last CNF is therefore minimally unsatisfiable. It is the entry `mu-2-3-1`:

| Value of 1 | Value of 2 | False clauses in $(\neg 1) \wedge (\neg 2) \wedge (1 \vee 2)$ |
| --- | --- | --- |
| false | false | $(1 \vee 2)$ only |
| true | false | $(\neg 1)$ only |
| false | true | $(\neg 2)$ only |
| true | true | $(\neg 1)$ and $(\neg 2)$ |

Each of the first three rows is the own assignment of one clause.

### Telling classes apart

Two CNFs are in the same class if renaming and flipping variables turns one into the other.
To find this out, each CNF is drawn as a graph with colored vertices.
[canonaut](https://github.com/um-univie/canonaut) then redraws the graph in a standard way,
so that CNFs of the same class give the same graph. canonaut, by Manuel Uhlir and Christoph
Flamm, is a Rust implementation of the [nauty](https://pallini.di.uniroma1.it/) algorithm. See normal-form's page on
[isomorphism](https://vaibhavkarve.github.io/normal-form/isomorphism/).

Enumeration needs no SAT solver.

## 2. Pick the first of each class

Which CNF of a class nauty picks depends on the version of nauty. That choice is also hard
to work out by hand. So the catalog stores a CNF that anyone can find, using these steps:

1. Sort the integers of each clause, so that `[2, -1]` becomes `[-1, 2]`.
2. Sort the clauses as lists. So `[-2]` comes before `[-2, 1]`, which comes before `[-1]`.
3. Do this for every renaming and flipping of the variables: $2^n \, n!$ of them.
4. Keep the CNF that comes **first**.

To generate the data, normal-form's `first_forms` does these steps. To look up a CNF, the
`find` method of this package does the same steps with Python's standard library alone.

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

An *automorphism* is a renaming and flipping that leaves a CNF unchanged. To count them,
count how many of the renamings and flippings above give the first CNF.

## 3. Check the result

The tests check the data in several ways. They run on every change.

| Check | The mistake it would catch |
| --- | --- |
| MiniSat, through [PySAT](https://pysathq.github.io/), finds each entry unsatisfiable, and satisfiable with any one clause removed | A wrong entry |
| A second test checks the same without a solver | A mistake in how the solver is called |
| Each entry is the first CNF of its class, and no two entries are the same | A class listed twice |
| Trying every set of clauses, for up to 3 variables, finds the same classes | A missing class |
| The disjoint entries give [OEIS A018926](https://oeis.org/A018926) | A missing class, up to 4 variables |
| The saturated entries give the counts of [Peitl and Szeider](results.md#saturated-entries) | A missing class, up to 4 variables |
| Running the generator again writes the same files | A file edited by hand |

The [results page](results.md#checks-against-published-counts) explains the two comparisons
with published counts.

## Build it yourself

With [uv](https://docs.astral.sh/uv/) installed:

```shell
git clone https://github.com/vaibhavkarve/unsat-catalog
cd unsat-catalog
uv run python scripts/generate.py
uv run python -m unsat_catalog.bundle data dist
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
