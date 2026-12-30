# Results

## How many there are

Each row below counts the classes of minimally unsatisfiable (MU) CNFs with exactly that
many variables. The columns limit the number of literals in a clause. The limit "at most 3"
includes the clauses of 1 and 2 literals too.

--8<-- "docs/assets/mu-counts.md"

- A number in plain type is exact.
- A number in italics is an *estimate* from random samples. The
  [benchmarks page](benchmarks.md#how-the-estimate-is-made) explains how it is made.
- "Not known" means that we have neither a count nor an estimate.

The catalog's data has the entries of any length up to 4 variables, the entries of at most
3 literals for [5 variables](data.md#five-variables), and the entries of at most 2 literals
for [up to 8 variables](data.md#at-most-2-literals).

The numbers of clauses of all the entries up to 4 variables are:

| Variables | Clauses |
| --- | --- |
| 1 | 2 |
| 2 | 3 to 4 |
| 3 | 4 to 8 |
| 4 | 5 to 16 |

## Clauses of at most 2 literals

CNFs with at most 2 literals in each clause are fully understood. Abbasizanjani and
Kullmann [9] describe every MU CNF of this kind. So these CNFs can be counted without
listing them, for any number of variables.

An MU CNF with $n$ variables and clauses of at most 2 literals has $n + k$ clauses, where
$k$ is from 1 to $n$. The number $k$ is called the *deficiency*. With 3 variables:

| Deficiency | Clauses | Classes |
| --- | --- | --- |
| 1 | 4 | 4 |
| 2 | 5 | 2 |
| 3 | 6 | 1 |

These add up to the 7 in the table above. `scripts/count_two.py` computes the numbers, and
its first lines explain how. The tests compare the numbers with a search for up to 5
variables.

<figure class="fig">
--8<-- "docs/assets/figures/growth.svg"
<figcaption><strong>Figure 1. The number of classes grows very fast.</strong></figcaption>
</figure>

## By number of clauses

<figure class="fig">
--8<-- "docs/assets/figures/by-clauses-3.svg"
<figcaption><strong>Figure 2. Three variables.</strong></figcaption>
</figure>

<figure class="fig">
--8<-- "docs/assets/figures/by-clauses-4.svg"
<figcaption><strong>Figure 3. Four variables.</strong> The counts peak at 10 clauses.</figcaption>
</figure>

## Bounds on the number of clauses

A minimally unsatisfiable (MU) CNF with $n$ variables and $m$ clauses has
$n + 1 \le m \le 2^n$.

- **At least $n + 1$.** This is known as Tarsi's lemma; see Aharoni and Linial [1]. The
  difference $m - n$ is called the *deficiency*. Much is known about the CNFs with
  deficiency 1 [2]. The catalog has 1, 2, 10 and 86 of them for 1 to 4 variables.
- **At most $2^n$.** For each clause, some assignment makes that clause false and all
  the others true. No two clauses can use the same assignment, and there are only $2^n$.
  Only one class has $2^n$ clauses. In it, every clause contains every variable.

<figure class="fig">
--8<-- "docs/assets/figures/plot-3-0.svg"
<figcaption><strong>Figure 4. An entry with the fewest clauses.</strong> The variables 1, 2 and 3 are shown as a, b and c.</figcaption>
</figure>

## Families

- An entry is **saturated** if you can't lengthen any clause. Adding a variable to a clause,
  one that the clause doesn't have yet, always makes the CNF satisfiable. Each entry records
  this as [`saturated`](data.md#saturated-cnfs).
- An entry is **disjoint**, or *hitting*, if no assignment makes two clauses false.

<figure class="fig">
--8<-- "docs/assets/figures/families.svg"
<figcaption><strong>Figure 5. Saturated and disjoint entries are a small part of the whole.</strong></figcaption>
</figure>

## Symmetries

<figure class="fig">
--8<-- "docs/assets/figures/symmetries.svg"
<figcaption><strong>Figure 6. Most entries with 4 variables have no symmetry.</strong> A count of 1 means that every renaming or flipping changes the CNF.</figcaption>
</figure>

## Checks against published counts

### Saturated entries

Peitl and Szeider [3] count one kind of saturated minimally unsatisfiable CNF, for up to 10
clauses. In these CNFs, every literal is in at least two clauses. They group CNFs into the
same classes as this catalog does, and they publish their CNFs [4]. Where both have a
count, the counts are equal.

| Variables | Clauses | Peitl and Szeider | This catalog |
| --- | --- | --- | --- |
| 2 | 4 | 1 | 1 |
| 3 | 5 | 1 | 1 |
| 3 | 6 | 3 | 3 |
| 3 | 7 | 1 | 1 |
| 3 | 8 | 1 | 1 |
| 4 | 6 | 1 | 1 |
| 4 | 7 | 14 | 14 |
| 4 | 8 | 59 | 59 |
| 4 | 9 | 87 | 87 |
| 4 | 10 | 96 | 96 |

With 4 variables the catalog also has 71, 45, 14, 5, 1 and 1 such CNFs with 11 to 16
clauses.

### Disjoint entries and OEIS A018926

[OEIS A018926](https://oeis.org/A018926) counts the ways to cut an $n$-dimensional cube
into smaller cubes: 1, 2, 8, 154, 89512.

Here is how this relates to CNFs. Think of each assignment as a corner of the cube. The
assignments that make one clause false are the corners of a smaller cube. In a disjoint CNF,
each corner belongs to exactly one clause. So the clauses cut the cube into smaller cubes.

To get the same numbers from the catalog:

1. A disjoint entry with $k$ variables and $a$ automorphisms stands for $2^k \, k! / a$ CNFs.
2. Multiply by the number of ways to choose those $k$ variables out of $n$.
3. Add these up over all the disjoint entries with up to $n$ variables.
4. Add 1, for the cube left whole.

This gives 1, 2, 8, 154, 89512.

## References

1. R. Aharoni and N. Linial, *Minimal non-two-colorable hypergraphs and minimal
   unsatisfiable formulas*, J. Combin. Theory Ser. A 43 (1986), 196–204.
2. O. Kullmann and X. Zhao, [*Parameters for minimal unsatisfiability*](https://arxiv.org/abs/1505.02318), 2015.
3. T. Peitl and S. Szeider, [*Finding the hardest formulas for resolution*](https://jair.org/index.php/jair/article/download/12589/26717/28247),
   J. Artificial Intelligence Research 72 (2021), 69–97.
4. T. Peitl and S. Szeider, [their catalog of formulas](https://doi.org/10.5281/zenodo.3951545), Zenodo.
5. Y. Filmus, E. A. Hirsch, S. Kurz, F. Ihringer, A. Riazanov, A. Smal and M. Vinyals,
   [*Irreducible subcube partitions*](https://arxiv.org/abs/2212.14685), which studies disjoint
   CNFs that can't be split into smaller ones.
6. V. Karve and A. N. Hirani, [*GraphSAT: a decision problem connecting satisfiability and
   graph theory*](https://arxiv.org/abs/2105.11390).
7. M. Uhlir and C. Flamm, [*canonaut: a safe Rust implementation of the nauty graph
   canonicalization algorithm*](https://doi.org/10.5281/zenodo.21904399), the
   [library](https://github.com/um-univie/canonaut) that finds which CNFs are in the same class.
8. H. Kleine Büning and O. Kullmann, *Minimal unsatisfiability and autarkies*, in Handbook of
   Satisfiability, IOS Press (2009), 339–401. A survey that writes MU for "minimally
   unsatisfiable".
9. H. Abbasizanjani and O. Kullmann,
   [*The classification of minimally unsatisfiable 2-CNFs*](https://arxiv.org/abs/2003.03639).

## How to cite

See [how to cite](index.md#how-to-cite) on the home page.
