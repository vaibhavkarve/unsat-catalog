# Using the Python package

`unsat_catalogue` reads the database. The package needs Python 3.11 or newer, and only the
standard library.

```shell
pip install git+https://github.com/vaibhavkarve/unsat-catalogue
```

## Open the catalogue

```python
from unsat_catalogue import Catalogue, Entry

catalogue: Catalogue = Catalogue.download()
```

The first call downloads the data release that matches the package, and keeps it in
`~/.cache/unsat-catalogue`. Later calls use that copy. To open a database that you already
have, write `Catalogue(Path("unsat-catalogue.db"))`.

A `Catalogue` can also be used in a `with` block, which closes it at the end.

## Get an entry by its id

An id has the form `mu-<variables>-<clauses>-<number>`. "mu" stands for minimally
unsatisfiable (MU).

```pycon
>>> entry: Entry | None = catalogue.get("mu-2-3-1")
>>> entry
Entry(id='mu-2-3-1', n=2, m=3, clauses=((-2,), (-1,), (1, 2)), automorphisms=2)
>>> catalogue.get("mu-9-9-9") is None
True

```

## List entries by size

`select` takes the number of variables, the number of clauses, both or neither. The method returns
an iterator, so the entries are not all loaded at once.

```pycon
>>> [e.id for e in catalogue.select(n=2)]
['mu-2-3-1', 'mu-2-3-2', 'mu-2-4-1']
>>> sum(1 for e in catalogue.select(m=4))
11

```

## Find your own CNF

`find` takes your own clauses, with any positive integers as variables. It returns the entry
in the same class as your CNF: the one you get by renaming and flipping its variables.

```pycon
>>> catalogue.find([[7], [-7, 9], [-9]]).id
'mu-2-3-1'
>>> catalogue.find([[1, 2]]) is None  # Satisfiable, so it has no entry.
True

```

`None` means that the CNF is not minimally unsatisfiable, or that it has more than
4 variables.

## Versions

```pycon
>>> sorted(catalogue.versions)
['canonaut', 'code', 'data', 'normal-form']
>>> catalogue.close()

```

## Reference

[API reference](api.md) lists every class and function.
