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

The 5-variable entries with at most 3 literals are a
[download on each data release](data.md#five-variables). To check their number,
`scripts/count.py` counts them without listing them. It grows a CNF one clause at a time. A clause is kept only if every clause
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
- **Search.** normal-form's search is a tree, and each step extends a CNF by one clause. The
  benchmark runs those steps on 5 variables, but keeps only a random sample of CNFs at each
  level of the tree. This gives the work and the time for each entry that the sample finds.
  Both are then multiplied by the number of entries.
- **Writing.** The time to write a few of the sampled entries, multiplied by the number of
  entries.
- **Memory and disk.** The search holds fixed tables of all renamings in memory, and writes
  the CNFs that it finds to temporary files. The generator then reads the files back in
  order.

The number of entries is known to within a factor of 2 or so, and the times are about as
rough. The conclusion does not change: the current
method can't generate the file for 5 variables.
