# How the data is structured

## An entry

<figure class="fig">
--8<-- "docs/assets/figures/anatomy.svg"
<figcaption><strong>Figure 1. The fields of one entry.</strong></figcaption>
</figure>

The "mu" in an `id` is short for *minimally unsatisfiable*. The abbreviation MU is standard in
research on SAT [(Kleine Büning and Kullmann)](results.md#references). The rest of the `id` is
this catalog's own: the number of variables, the number of clauses, and a number that tells
apart the entries of that size.

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | text | `mu-<variables>-<clauses>-<number>` |
| `n` | integer | The number of variables. They are `1` to `n` |
| `m` | integer | The number of clauses |
| `clauses` | list of lists | The CNF. `3` is variable 3 and `-3` is its negation |
| `automorphisms` | integer | How many ways of renaming and flipping variables give back the same CNF. Changing nothing counts as one |
| `saturated` | true or false | Whether the CNF is [saturated](#saturated-cnfs) |

The clauses are written in a fixed order. See
[how the first CNF of a class is picked](computation.md#1-pick-one-cnf-from-each-class).
Entries with the same `n` and `m` are sorted in the same way, and numbered 1, 2, 3 and so on.
That number is the last part of the `id`.

## Saturated CNFs

Every entry is *minimally unsatisfiable*: it is unsatisfiable, and deleting any one clause
makes it satisfiable. An entry is also *saturated* if adding any literal to any one clause
makes it satisfiable. The literal is of a variable that the clause doesn't have yet.

For example, take $(a) \land (\lnot a \lor b) \land (\lnot b)$. Adding $\lnot a$ to the last
clause leaves the CNF unsatisfiable, so this CNF is not saturated. The CNF
$(a) \land (\lnot a \lor b) \land (\lnot a \lor \lnot b)$ is saturated.

## Graphs

The *graph* of a CNF has one edge for each clause: the set of variables of the clause. The
graph of $(a) \land (\lnot a \lor b) \land (\lnot a \lor \lnot b)$ has the edge $a$ once
and the edge $ab$ twice. A graph is *unsatisfiable* if some CNF with that graph is
unsatisfiable. An unsatisfiable graph is

- *minimal* if deleting any one edge leaves a graph on which every CNF is satisfiable, and
- *saturated* if adding a vertex to any one edge gives a graph on which every CNF is
  satisfiable. The vertex is one that the edge doesn't have yet. A saturated graph is
  always minimal.

An unsatisfiable graph is also *witness-saturated* if at least one CNF on it is saturated.
That CNF is the witness. A saturated graph is always witness-saturated, because every
unsatisfiable CNF on it is saturated. The other direction fails: a graph can have one
saturated CNF and another unsatisfiable CNF that is not saturated.

The graph files list the graph of every entry, one for each class of isomorphic graphs.
Every minimal graph is the graph of some entry, so the files have every minimal and every
saturated graph of their size. They have every witness-saturated graph too, since a saturated
CNF is an entry.

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | text | `g-<vertices>-<edges>-<number>` |
| `n` | integer | The number of vertices. They are `1` to `n` |
| `m` | integer | The number of edges. An edge that occurs twice counts twice |
| `edges` | list of lists | The edges, each as often as it occurs |
| `cnfs` | integer | How many entries have this graph |
| `saturated_cnfs` | integer | How many of those entries are saturated |
| `minimal` | true or false | Whether the graph is minimal |
| `saturated` | true or false | Whether the graph is saturated |
| `witness_saturated` | true or false | Whether the graph is witness-saturated |

```json
{"id":"g-2-3-1","n":2,"m":3,"edges":[[1],[2],[1,2]],"cnfs":1,"saturated_cnfs":0,"minimal":true,"saturated":false,"witness_saturated":false}
```

| Vertices | Graphs | Minimal | Saturated | Witness-saturated |
| --- | --- | --- | --- | --- |
| 1 | 1 | 1 | 1 | 1 |
| 2 | 3 | 3 | 2 | 2 |
| 3 | 33 | 24 | 10 | 10 |
| 4 | 3,614 | 771 | 167 | 172 |

With up to 4 vertices, every witness-saturated graph is also minimal. So on these graphs,
being witness-saturated and not saturated means that the graph is minimal and has both kinds
of entry. There are 5 such graphs, all with 4 vertices.

## JSON Lines files

The folder [`data/`](https://github.com/vaibhavkarve/unsat-catalog/tree/main/data) holds
the original copy of the data. The database is built from it.

| File | Holds |
| --- | --- |
| `n1.jsonl` to `n4.jsonl` | The entries with that many variables, one [JSON](https://jsonlines.org/) object per line |
| `n5-max2lit.jsonl` to `n8-max2lit.jsonl` | The entries with 5 to 8 variables whose clauses have [at most 2 literals](#at-most-2-literals) |
| `graphs-n1.jsonl` to `graphs-n4.jsonl` | The [graphs](#graphs) of the entries with that many variables |
| `graphs-n5-max2lit.jsonl` to `graphs-n8-max2lit.jsonl` | The graphs of the entries of at most 2 literals |
| `VERSION` | The version of the data |
| `versions.json` | The date the data was generated, and the versions of normal-form and canonaut |

Each of `n1.jsonl` to `n4.jsonl` has every entry with its number of variables.
[Every entry up to 3 variables](entries.md) lists the smaller files.

Data 0.0.5 was generated on 2026-12-30 with normal-form 0.7.18 and canonaut
1.4.0. The graphs use multihypergraph 0.2.5. `versions.json` records them.

```json
{"id":"mu-2-3-1","n":2,"m":3,"clauses":[[-2],[-1],[1,2]],"automorphisms":2,"saturated":true}
```

## At most 2 literals

The catalog also lists, for up to 8 variables, the CNFs in which every clause has at most 2
literals. This is the case known as 2-SAT.

| Variables | Entries | Where they are |
| --- | --- | --- |
| 1 to 4 | 26 | Among the other entries of `n1.jsonl` to `n4.jsonl` |
| 5 | 32 | `n5-max2lit.jsonl` |
| 6 | 72 | `n6-max2lit.jsonl` |
| 7 | 165 | `n7-max2lit.jsonl` |
| 8 | 403 | `n8-max2lit.jsonl` |

The entries have the same fields as the others. Each `id` in these four files ends in
`max2lit`, as in `mu-5-6-1-max2lit`. The number before it counts only the listed CNFs of
that size. The files are in `data/` and attached to each
[data release](https://github.com/vaibhavkarve/unsat-catalog/releases) from 0.0.4 on. The
SQLite database and the Python package don't include these entries.

normal-form's search can't reach 8 variables in reasonable time. So these files are made a
different way, which uses the
[structure of these CNFs](results.md#clauses-of-at-most-2-literals).
`scripts/two_literals.py` starts from the entries with one variable less, and explains how.

## Five variables

A full list for 5 variables would have about 10 trillion entries and take about 3 PB. So for
5 variables, the catalog lists only the CNFs in which every clause has at most 3 literals.
This is the case known as 3-SAT. It is the smallest clause size for which SAT is NP-complete.
There are 5,669,260 such CNFs.

A minimally unsatisfiable CNF with a longer clause, such as $(a \lor b \lor c \lor d)$, is
not in this list.

The file is `n5-max3lit.jsonl.gz`, about 36 MB, or 1 GB when unpacked. It is too large to
keep in the repository, so it is attached to each
[data release](https://github.com/vaibhavkarve/unsat-catalog/releases) from 0.0.3 on. The
SQLite database and the Python package don't include these entries.

```shell
curl -LO https://github.com/vaibhavkarve/unsat-catalog/releases/download/data-v0.0.5/n5-max3lit.jsonl.gz
gunzip -c n5-max3lit.jsonl.gz | head -n 3
```

The file [`data/n5-max3lit.sha256`](https://github.com/vaibhavkarve/unsat-catalog/blob/main/data/n5-max3lit.sha256)
has the checksum of the unpacked file. To check your download:

```shell
gunzip -k n5-max3lit.jsonl.gz
sha256sum -c n5-max3lit.sha256
```

The entries have the same fields as the others. Each `id` ends in `max3lit`, as in
`mu-5-6-1-max3lit`. The number before it counts only the listed CNFs of that size.

## SQLite database

Each [data release](https://github.com/vaibhavkarve/unsat-catalog/releases) has
`unsat-catalog.db.gz`, a gzipped [SQLite](https://sqlite.org/) database with all the
entries.

<figure class="fig">
--8<-- "docs/assets/figures/schema.svg"
<figcaption><strong>Figure 2. The tables of the database.</strong></figcaption>
</figure>

`clauses` is stored as JSON without spaces, such as `[[-2],[-1],[1,2]]`. No two entries have the same
`clauses`, and the database indexes the column, so looking up a CNF by its clauses is fast. There is also an index on `n` and `m`.

```shell
gunzip unsat-catalog.db.gz
sqlite3 unsat-catalog.db "SELECT id, clauses FROM entries WHERE n = 3 AND m = 4"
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

The data and the code have separate versions. Release tags look like
`data-v0.0.1` for the data and `v0.1.0` for the code. While the data is at 0.0, a later release
may change an `id`. Cite the data version that you used.
