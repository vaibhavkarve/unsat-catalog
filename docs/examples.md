# Questions you can answer

Each example below runs as part of the tests, so its output is what you will get.

```python
from collections import Counter
from math import factorial

from unsat_catalogue import Catalogue, Entry

catalogue: Catalogue = Catalogue.download()
```

## Which clauses make my CNF unsatisfiable, and what shape are they?

Remove clauses as long as the rest stays unsatisfiable. What is left is minimally
unsatisfiable, so the catalogue has it (if it uses at most 4 variables). This simple test of
satisfiability tries every assignment, which is fine for a few variables.

```python
from itertools import product


def satisfiable(clauses: list[list[int]]) -> bool:
    names: list[int] = sorted({abs(x) for clause in clauses for x in clause})
    return any(
        all(any(value[abs(x)] == (x > 0) for x in clause) for clause in clauses)
        for bits in product([False, True], repeat=len(names))
        for value in [dict(zip(names, bits))]
    )


def core(clauses: list[list[int]]) -> list[list[int]]:
    kept: list[list[int]] = list(clauses)
    for clause in clauses:
        without: list[list[int]] = [c for c in kept if c is not clause]
        if not satisfiable(without):
            kept = without
    return kept
```

```pycon
>>> mine: list[list[int]] = [[5, 8], [5, -8], [3, 5], [-5, 3], [-3, 8], [-3, -8]]
>>> core(mine)
[[3, 5], [-5, 3], [-3, 8], [-3, -8]]
>>> catalogue.find(core(mine)).id
'mu-3-4-10'

```

## How few and how many clauses can a minimally unsatisfiable CNF have?

```pycon
>>> for n in (1, 2, 3, 4):
...     sizes: list[int] = [e.m for e in catalogue.select(n=n)]
...     print(n, min(sizes), max(sizes))
1 2 2
2 3 4
3 4 8
4 5 16

```

The smallest is always $n + 1$ and the largest $2^n$. See
[bounds on the number of clauses](results.md#bounds-on-the-number-of-clauses).

## How many CNFs are there before identifying renamings?

A class with $a$ automorphisms holds $2^n \, n! / a$ different CNFs.

```pycon
>>> for n in (1, 2, 3, 4):
...     print(n, sum(2**n * factorial(n) // e.automorphisms for e in catalogue.select(n=n)))
1 1
2 9
3 839
4 15094085

```

## Which entries are the most symmetric?

```pycon
>>> best: Entry = max(catalogue.select(n=3), key=lambda e: e.automorphisms)
>>> best.id, best.m, best.automorphisms
('mu-3-8-1', 8, 48)

```

That is the CNF with all 8 clauses on 3 variables.

<figure class="fig">
--8<-- "docs/assets/figures/plot-3-38.svg"
<figcaption><strong>Figure 1. The most symmetric entry with 3 variables.</strong> The variables 1, 2 and 3 are shown as a, b and c. Every clause is needed.</figcaption>
</figure>

## Which entries have only short clauses?

These are the 2-CNFs, whose satisfiability can be decided quickly.

```pycon
>>> for n in (1, 2, 3, 4):
...     print(n, sum(all(len(c) <= 2 for c in e.clauses) for e in catalogue.select(n=n)))
1 1
2 3
3 7
4 15

```

## Which entries are Horn?

A clause is *Horn* if it has at most one variable that is not negated.

```pycon
>>> horn: list[Entry] = [
...     e for e in catalogue.select() if all(sum(x > 0 for x in c) <= 1 for c in e.clauses)
... ]
>>> [e.id for e in horn]
['mu-1-2-1']

```

Only one entry is Horn *as written*. Flipping variables changes which clauses are Horn, and
the catalogue keeps one CNF of each class. So ask whether **some** flipping is Horn:

```python
def flips_to_horn(entry: Entry) -> bool:
    return any(
        all(sum(x * signs[abs(x) - 1] > 0 for x in c) <= 1 for c in entry.clauses)
        for signs in product((1, -1), repeat=entry.n)
    )
```

```pycon
>>> [sum(map(flips_to_horn, catalogue.select(n=n))) for n in (1, 2, 3, 4)]
[1, 2, 9, 76]

```

The same care applies to any property that flipping can change.

## Do two clauses ever fail together?

In a **disjoint** entry (also called *hitting*), every two clauses have a variable with
opposite signs. So each assignment makes exactly one clause false.

```python
def disjoint(entry: Entry) -> bool:
    return all(
        any(-x in other for x in clause)
        for i, clause in enumerate(entry.clauses)
        for other in entry.clauses[i + 1 :]
    )
```

```pycon
>>> [sum(map(disjoint, catalogue.select(n=n))) for n in (1, 2, 3, 4)]
[1, 2, 11, 419]
>>> Counter(e.m for e in filter(disjoint, catalogue.select(n=3)))
Counter({5: 4, 6: 3, 4: 2, 7: 1, 8: 1})

```

## Does my SAT solver agree?

Give your solver each entry, and each entry with one clause removed. Put your solver where
`satisfiable` is.

```python
def check(entry: Entry) -> None:
    clauses: list[list[int]] = [list(c) for c in entry.clauses]
    assert not satisfiable(clauses), entry.id
    for i in range(len(clauses)):
        assert satisfiable(clauses[:i] + clauses[i + 1 :]), (entry.id, i)


for found in catalogue.select(n=3):
    check(found)
```

## Without Python

The same questions can be asked in SQL.

```shell
sqlite3 unsat-catalogue.db "SELECT n, m, count(*) FROM entries GROUP BY n, m"
```

```python
catalogue.close()
```
