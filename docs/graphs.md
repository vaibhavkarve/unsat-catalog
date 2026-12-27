# The graphs of the entries

[GraphSAT](https://vaibhavkarve.github.io/graphsat/) studies which graphs can carry an
unsatisfiable CNF. A CNF gives a graph by
[GraphSAT's map called $\pi$](https://vaibhavkarve.github.io/graphsat/theory/#from-cnfs-to-graphs):

1. Each variable becomes a vertex.
2. Each clause becomes an edge on the variables of the clause. Negations are dropped.

For example, $\pi$ maps the entry `mu-2-3-1`, which is
$(\neg 2) \wedge (\neg 1) \wedge (1 \vee 2)$, to the graph with the three edges
$2$, $1$ and $12$.

Clauses that differ only in their negations give copies of the same edge. An edge can also
have one vertex or three vertices. Such a graph is called a *multi-hypergraph*.

This page applies $\pi$ to every entry with up to 3 variables. Two graphs are
*isomorphic* if renaming the vertices of one gives the other. Each graph is drawn once up
to isomorphism, with the ids of all the entries that give it. The
[list of entries](entries.md) shows the CNF of each id.

## How to read a picture

The pictures are drawn by
[multihypergraph](https://vaibhavkarve.github.io/multihypergraph/plotting/).

- A dot is a vertex.
- A line is an edge with two vertices.
- A tinted region is an edge with three vertices.
- A ring around a dot is an edge with that vertex alone. If the vertex is in no other edge,
  the dot itself stands for that edge.
- A label such as `×4` says that the graph has 4 copies of the edge.

## How to read the list of edges

Under each picture, the edges of the graph are listed in *exponent notation*:

- An edge is written as its vertices. So `12` is the edge with the vertices 1 and 2.
- An edge that occurs more than once is written once, in parentheses. The exponent is the
  number of copies. So (12)² stands for two copies of the edge `12`.

For example, the entry `mu-2-4-1` has four clauses on the variables 1 and 2. The list under
its graph is (12)⁴.

--8<-- "docs/assets/graphs.md"
