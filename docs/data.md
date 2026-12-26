# How the data is structured

## An entry

<figure class="fig">
--8<-- "docs/assets/figures/anatomy.svg"
<figcaption><strong>Figure 1. The fields of one entry.</strong></figcaption>
</figure>

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | text | `mu-<variables>-<clauses>-<number>` |
| `n` | integer | The number of variables. They are `1` to `n` |
| `m` | integer | The number of clauses |
| `clauses` | list of lists | The CNF. `3` is variable 3 and `-3` is its negation |
| `automorphisms` | integer | How many renamings and flips leave the CNF unchanged, counting the one that changes nothing |

The clauses are written in a fixed order, explained under
[the first of each class](computation.md#2-pick-the-first-of-each-class). The number at the
end of an `id` counts the entries with the same `n` and `m` in that order.

## JSON Lines files

The folder [`data/`](https://github.com/vaibhavkarve/unsat-catalogue/tree/main/data) is the
source of the catalogue.

| File | Holds |
| --- | --- |
| `n1.jsonl` to `n4.jsonl` | The entries with that many variables, one [JSON](https://jsonlines.org/) object per line |
| `VERSION` | The version of the data |
| `versions.json` | The versions of normal-form and canonaut that computed it |

Each file is complete for its number of variables.

```json
{"id":"mu-2-3-1","n":2,"m":3,"clauses":[[-2],[-1],[1,2]],"automorphisms":2}
```

## SQLite database

Each [data release](https://github.com/vaibhavkarve/unsat-catalogue/releases) has
`unsat-catalogue.db.gz`, a gzipped [SQLite](https://sqlite.org/) database with all the
entries.

<figure class="fig">
--8<-- "docs/assets/figures/schema.svg"
<figcaption><strong>Figure 2. The tables of the database.</strong></figcaption>
</figure>

`clauses` is stored as JSON without spaces, such as `[[-2],[-1],[1,2]]`. It is unique, so
looking up a CNF by its clauses is fast. There is also an index on `n` and `m`.

```shell
gunzip unsat-catalogue.db.gz
sqlite3 unsat-catalogue.db "SELECT id, clauses FROM entries WHERE n = 3 AND m = 4"
```

## DIMACS

To give an entry to a SAT solver, write it in the
[DIMACS format](https://vaibhavkarve.github.io/normal-form/dimacs/): a header line, then one
line for each clause, ending in `0`.

```pycon
>>> clauses: list[list[int]] = [[-2], [-1], [1, 2]]
>>> print(f"p cnf 2 {len(clauses)}")
p cnf 2 3
>>> for clause in clauses:
...     print(*clause, 0)
-2 0
-1 0
1 2 0

```

## Versions

The data and the code have separate versions. A data release is tagged `data-v` and its
version, and a code release `v` and its version. While the data is at 0.0, a later release
may change an `id`. Cite the data version that you used.
