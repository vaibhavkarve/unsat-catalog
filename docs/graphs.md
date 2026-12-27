# The graphs of the entries

[GraphSAT](https://vaibhavkarve.github.io/graphsat/) studies which graphs can carry an
unsatisfiable CNF. A CNF gives a graph by a map called
[$\\pi$](https://vaibhavkarve.github.io/graphsat/theory/#from-cnfs-to-graphs):

1. Each variable becomes a vertex.
2. Each clause becomes an edge on the variables of the clause. Negations are dropped.

For example, $\\pi$ maps the entry `mu-2-3-1`, which is
$(\\neg 2) \\wedge (\\neg 1) \\wedge (1 \\vee 2)$, to the graph with the three edges
$2$, $1$ and $12$.

Clauses that differ only in their negations give copies of the same edge. An edge can also
have one vertex or three vertices. Such a graph is called a *multi-hypergraph*.

This page applies $\\pi$ to every entry with up to 3 variables. Two graphs are
*isomorphic* if renaming the vertices of one gives the other. Each graph is drawn once up
to isomorphism, with the ids of all the entries that give it. The
[list of entries](entries.md) shows the CNF of each id.

## How to read a picture

The pictures are drawn by
[multihypergraph](https://vaibhavkarve.github.io/multihypergraph/plotting/).

- A dot is a vertex.
- A line is an edge with two vertices. Curves side by side are copies of one edge.
- A tinted region is an edge with three vertices. Nested outlines are copies of the edge.
- A ring around a dot is a further edge with that vertex alone. A dot stands for one such
  edge if its vertex is in no other edge.

--8<-- "docs/assets/graphs.md"
