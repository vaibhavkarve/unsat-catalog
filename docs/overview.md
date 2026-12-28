# What the data is, and what it is for

## CNFs and satisfiability

A CNF (conjunctive normal form) is an "and" of **clauses**. Each clause is an "or" of
variables and negated variables. This one has two variables and three clauses:

$$(\neg 2) \wedge (\neg 1) \wedge (1 \vee 2)$$

It is **unsatisfiable**: no choice of true and false for 1 and 2 makes every clause true.
It is also **minimally** unsatisfiable: if you remove any one clause, the rest can all be
true.

Researchers often write **MU** for "minimally unsatisfiable". That is the "mu" at the start
of every id in this catalog.

## Why the minimal ones

Every unsatisfiable CNF contains a minimally unsatisfiable one, called an *unsatisfiable
core*. The core is the reason why the whole CNF is unsatisfiable. So a list of the
small ones shows every way that a few variables can make a CNF unsatisfiable.

## One CNF for each class

You can rename the variables of a CNF. You can also *flip* a variable, which means swapping
it with its negation everywhere. Neither changes whether the CNF is satisfiable. CNFs that
turn into each other this way form a *class*, and the catalog keeps one CNF from each
class. That CNF is called an *entry*. Its id, such as `mu-2-3-1`, says
that the entry is MU, has 2 variables and 3 clauses, and is number 1 of that size.

<figure class="fig">
--8<-- "docs/assets/figures/classes.svg"
<figcaption><strong>Figure 1. Three ways to write one entry.</strong> Flipping variables turns each CNF at the top into the entry at the bottom, so all of them are in one class.</figcaption>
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
<figcaption><strong>Figure 2. The four smallest entries.</strong> Each row is a clause. Every clause is highlighted, because all of them are needed to make the CNF unsatisfiable.</figcaption>
</figure>

## What you can do with it

| Use | How the data helps |
| --- | --- |
| Test a SAT solver | The solver should report every entry as unsatisfiable. With any one clause removed, the solver should report satisfiable |
| Test a core extractor | Given an entry, the extractor should return every clause |
| Teach | The examples are small enough to check by hand |
| Explore a conjecture | Test your claim on every small minimally unsatisfiable CNF |
| Recognize a pattern | Look up a CNF from your own work to see which entry matches it |
| Study graphs of CNFs | Use the complete list in work such as [GraphSAT](https://arxiv.org/abs/2105.11390) |

[Questions you can answer](examples.md) has code for several of these.

## What it does not cover

The catalog has every entry up to 4 variables. With 5 variables, it lists only the entries
[with at most 3 literals in each clause](data.md#five-variables). It also leaves out unsatisfiable CNFs that are not
minimal, which means that some clause can be removed and the rest is still unsatisfiable.
Such a CNF contains a minimally unsatisfiable one. If that one has at most 4 variables, you
can find it in the catalog.
