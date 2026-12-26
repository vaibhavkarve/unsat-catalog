# What the data is, and what it is for

## CNFs and satisfiability

A CNF (conjunctive normal form) is an "and" of **clauses**. Each clause is an "or" of
variables and negated variables. This one has two variables and three clauses:

$$(\neg 2) \wedge (\neg 1) \wedge (1 \vee 2)$$

It is **unsatisfiable**: no choice of true and false for 1 and 2 makes every clause true.
It is also **minimally** unsatisfiable: if you remove any one clause, the rest can all be
true.

## Why the minimal ones

Every unsatisfiable CNF contains a minimally unsatisfiable one, called an *unsatisfiable
core*. So the minimal ones are the basic reasons for unsatisfiability. A list of the small
ones is a list of all the small reasons.

## One CNF for each shape

Renaming variables, or swapping a variable with its negation everywhere, changes how a CNF
is written but not how it behaves. The catalogue keeps one CNF for each such class.

<figure class="fig">
--8<-- "docs/assets/figures/classes.svg"
<figcaption><strong>Figure 1. Three ways to write one entry.</strong> Each CNF at the top turns into the entry by flipping variables. Renaming variables makes no difference either.</figcaption>
</figure>

Here are all the classes with one and with two variables. The columns a and b are the
variables 1 and 2.

<figure class="fig">
<div class="plots">
<div>
<p>mu-1-2-1</p>
--8<-- "docs/assets/figures/plot-1-0.svg"
</div>
<div>
<p>mu-2-3-1</p>
--8<-- "docs/assets/figures/plot-2-0.svg"
</div>
<div>
<p>mu-2-3-2</p>
--8<-- "docs/assets/figures/plot-2-1.svg"
</div>
<div>
<p>mu-2-4-1</p>
--8<-- "docs/assets/figures/plot-2-2.svg"
</div>
</div>
<figcaption><strong>Figure 2. The four smallest entries.</strong> Each row is a clause. All of a CNF's clauses are highlighted, because a minimally unsatisfiable CNF is its own unsatisfiable core.</figcaption>
</figure>

## What you can do with it

| Use | How the data helps |
| --- | --- |
| Test a SAT solver | Every entry must be reported unsatisfiable, and satisfiable with any clause removed |
| Test a core extractor | The only core of an entry is the entry itself |
| Teach | Every small example of unsatisfiability is here, and can be checked by hand |
| Explore a conjecture | Check a claim about minimally unsatisfiable CNFs against every small case |
| Recognise a pattern | Find out which entry a CNF from your own work is |
| Study graphs of CNFs | Start from a complete list for work such as [GraphSAT](https://arxiv.org/abs/2105.11390) |

[Questions you can answer](examples.md) has code for several of these.

## What it does not cover

The catalogue stops at 4 variables. It does not list unsatisfiable CNFs that have a clause
to spare. Each of those contains a minimally unsatisfiable CNF, which is an entry here, up to
renaming and flipping, if it has at most 4 variables.
