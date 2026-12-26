# Results

## How many there are

| Variables | Classes | Clauses |
| --- | --- | --- |
| 1 | 1 | 2 |
| 2 | 3 | 3 to 4 |
| 3 | 39 | 4 to 8 |
| 4 | 42,220 | 5 to 16 |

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

A minimally unsatisfiable CNF with $n$ variables and $m$ clauses has
$n + 1 \le m \le 2^n$.

- **At least $n + 1$.** This is known as Tarsi's lemma; see Aharoni and Linial [1]. The
  difference $m - n$ is called the *deficiency*. CNFs of deficiency 1 are well understood
  [2]. The catalogue has 1, 2, 10 and 86 of them for 1 to 4 variables.
- **At most $2^n$.** Each clause must be the only false one under some assignment, and
  there are $2^n$ assignments. Only one class reaches the bound: all the clauses that use
  every variable.

<figure class="fig">
--8<-- "docs/assets/figures/plot-3-0.svg"
<figcaption><strong>Figure 4. An entry with the fewest clauses.</strong> The variables 1, 2 and 3 are shown as a, b and c.</figcaption>
</figure>

## Families

- An entry is **saturated** if adding any new variable to any clause makes it satisfiable.
- An entry is **disjoint**, or *hitting*, if no assignment makes two clauses false.

<figure class="fig">
--8<-- "docs/assets/figures/families.svg"
<figcaption><strong>Figure 5. Saturated and disjoint entries are a small part of the whole.</strong></figcaption>
</figure>

## Symmetries

<figure class="fig">
--8<-- "docs/assets/figures/symmetries.svg"
<figcaption><strong>Figure 6. Most entries with 4 variables have no symmetry.</strong> An automorphism count of 1 means that only doing nothing keeps the CNF the same.</figcaption>
</figure>

## Checks against published counts

### Saturated entries

Peitl and Szeider [3] count the saturated minimally unsatisfiable CNFs in which every
literal is in at least two clauses, for up to 10 clauses. They use the same notion of
isomorphism, and publish their CNFs [4]. The counts from this catalogue agree with theirs
wherever the two overlap.

| Variables | Clauses | Peitl and Szeider | This catalogue |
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

With 4 variables the catalogue also has 71, 45, 14, 5, 1 and 1 such CNFs with 11 to 16
clauses.

### Disjoint entries and OEIS A018926

[OEIS A018926](https://oeis.org/A018926) counts the ways to cut an $n$-dimensional cube
into smaller cubes: 1, 2, 8, 154, 89512. The assignments are the corners of the cube, and a
clause is false on a smaller cube of them. So a disjoint CNF is exactly such a cut.

The sequence counts every cut separately, and also the cube left whole. From the catalogue,
a disjoint class on $k$ variables stands for $2^k \, k! / a$ CNFs, where $a$ is its number
of automorphisms. Choosing which $k$ of the $n$ variables to use, and adding 1 for the whole
cube, gives the same numbers: 1, 2, 8, 154, 89512.

## References

1. R. Aharoni and N. Linial, *Minimal non-two-colorable hypergraphs and minimal
   unsatisfiable formulas*, J. Combin. Theory Ser. A 43 (1986), 196–204.
2. O. Kullmann and X. Zhao, [*Parameters for minimal unsatisfiability*](https://arxiv.org/abs/1505.02318), 2015.
3. T. Peitl and S. Szeider, [*Finding the hardest formulas for resolution*](https://jair.org/index.php/jair/article/download/12589/26717/28247),
   J. Artificial Intelligence Research 72 (2021), 69–97.
4. T. Peitl and S. Szeider, [their catalogue of formulas](https://doi.org/10.5281/zenodo.3951545), Zenodo.
5. Y. Filmus, E. A. Hirsch, A. Kurz, F. Ihringer, A. Riazanov, A. V. Smal and M. Vinyals,
   [*Irreducible subcube partitions*](https://arxiv.org/abs/2212.14685), on disjoint CNFs
   that have no smaller part of the same kind.
6. V. Karve and A. N. Hirani, [*GraphSAT: a decision problem connecting satisfiability and
   graph theory*](https://arxiv.org/abs/2105.11390).

7. M. Uhlir and C. Flamm, [*canonaut: a safe Rust implementation of the nauty graph
   canonicalization algorithm*](https://doi.org/10.5281/zenodo.21904399), the
   [library](https://github.com/um-univie/canonaut) that tells the classes of this catalogue apart.

## How to cite

```bibtex
@misc{unsat-catalogue,
  author = {Karve, Vaibhav and Hirani, Anil N.},
  title  = {unsat-catalogue: a catalogue of small minimally unsatisfiable {CNFs}},
  year   = {2026},
  note   = {Data version 0.0.1},
  url    = {https://github.com/vaibhavkarve/unsat-catalogue}
}
```
