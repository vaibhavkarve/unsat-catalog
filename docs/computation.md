# How the data is computed

<figure class="fig">
--8<-- "docs/assets/figures/pipeline.svg"
<figcaption><strong>Figure 1. From enumeration to a query.</strong></figcaption>
</figure>

## 1. Pick one CNF from each class

Two CNFs are in the same class if renaming and flipping variables turns one into the other.
The catalog stores one CNF of each class: a CNF that anyone can find, using these steps.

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

An *automorphism* is a renaming and flipping that leaves a CNF unchanged. To count them,
count how many of the renamings and flippings above give the first CNF.

## 2. List the first CNF of each class

[normal-form](https://vaibhavkarve.github.io/normal-form/) lists these CNFs with
`enumerate_first_forms(n, minimally_unsat=True)`, together with their numbers of
automorphisms. It starts with no clauses and adds one clause at a time, each later in sorted
order than the one before. It keeps a CNF only if no renaming and flipping gives a CNF that
comes earlier. So every CNF that it keeps is the first of its class, and each class is found
once.

Trying every set of clauses would take too long, so two rules skip most of them.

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

### Rule 2: every assignment must be falsified in the end

The goal is a CNF that no assignment satisfies. If some assignment still satisfies the CNF,
then a later clause must make that assignment false. So the search throws a CNF away when no
later clause can do that.

For example, take the CNF with the single clause $(1)$. The assignment with 1 true and 2
true satisfies it. The clauses that come after $(1)$ are $(1 \vee 2)$ and $(2)$, and neither
is false under that assignment. So the search throws $(1)$ away.

Enumeration needs no SAT solver.

The `find` method of this package does the steps of section 1 for a single CNF, with
Python's standard library alone.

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
| [canonaut](https://github.com/um-univie/canonaut) | Needed by normal-form's isomorphism module | Uhlir and Flamm, [*canonaut*](https://doi.org/10.5281/zenodo.21904399), Zenodo |
| [nauty](https://pallini.di.uniroma1.it/) | The algorithm that canonaut implements | McKay and Piperno, *Practical graph isomorphism, II*, J. Symbolic Comput. 60 (2014) |
| [PySAT](https://pysathq.github.io/) | Checking the entries | Ignatiev, Morgado and Marques-Silva, *PySAT: a Python toolkit for prototyping with SAT oracles*, SAT 2018 |
| [MiniSat](http://minisat.se/) | The solver that PySAT runs | Eén and Sörensson, *An extensible SAT-solver*, SAT 2003 |
| [SQLite](https://sqlite.org/) | The released database | |
| [Hypothesis](https://hypothesis.readthedocs.io/) | Random tests of the canonical form | |
