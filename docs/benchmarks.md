# Benchmarks

How long the data takes to generate, and what one more variable would need. Run
`just benchmark` to measure again.

<figure class="fig">
--8<-- "docs/assets/figures/timings.svg"
<figcaption><strong>Figure 1. Each variable costs far more than the one before.</strong></figcaption>
</figure>

## Each file

--8<-- "docs/assets/benchmarks.md"

## Clauses of at most 3 literals

If clauses may have at most 3 literals, far fewer entries remain. These counts are exact:

--8<-- "docs/assets/short-clauses.md"

The entries themselves are not listed or stored for 5 variables. To count them,
`scripts/count.py` grows a CNF one clause at a time. A clause is kept only if every clause
is still needed, and only one CNF of each isomorphism class is grown. Run `just count` to
count again.

## How the estimate is made

Nobody can list the entries with 5 variables, so the number of entries is estimated from
random samples.

- **Entries.** The CNFs are grown one clause at a time, as a tree. At each level of the tree,
  only a random sample of CNFs is kept, and each kept CNF stands for the dropped ones. With 4
  variables, this method gives the known count to within a few percent.
- **Size.** The number of entries times the mean length of an entry in the samples. The
  compressed size and the database size assume the same ratios as for 4 variables.
- **Time.** The measured time for 4 variables, multiplied by how many more CNFs the search
  would grow, and by how much longer each CNF takes. A second kind of sample estimates the
  number of CNFs.
- **Memory.** The search keeps all CNFs with the same number of clauses in memory. The
  estimate is the size of the largest such level.

The number of entries is known to within a factor of 2 or so. The times and the memory are
rougher, and could be off by a factor of 10. The conclusion does not change: the current
method can't generate the file for 5 variables.
