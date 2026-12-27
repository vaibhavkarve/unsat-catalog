# Agent instructions

The data is the point of this repository. Keep the code small: only what is needed to
generate the data, and to read it.

- One pull request per change.
- Every issue gets an effort label when it is filed: `effort: S` (under about an hour),
  `effort: M` (a few hours to a day), `effort: L` (several days) or `effort: XL` (a week or
  more, or needs design first).
- After every change run `just lint`, `just typecheck` and `just test`.
- `src/unsat_catalog/` uses only the standard library. Only `scripts/generate.py` and the
  tests may import normal-form, which is installed from PyPI only.
- A change to the code raises the patch number of its version (0.2.0 to 0.2.1). Only a
  change that breaks backward compatibility raises the minor number (0.2 to 0.3).
- Don't edit `data/*.jsonl` by hand. Run `just generate`.
- There are two versions. The data's is in `data/VERSION` and `unsat_catalog.DATA_VERSION`,
  and the code's is in `pyproject.toml`. A change to `data/` must raise the data version.
  The data stays at 0.0.x until it is stable; until then an `id` may change.
- After `just generate` with a new version of normal-form, run `just benchmark`.
- Python examples in the README and the docs are run by `tests/test_docs.py`. Add a new page
  with examples to `PAGES` there.
- After a change to `data/` or to `docs/assets/figures/generate.py`, run `just figures`.
- The docs site keeps to WCAG 2.2 level AA, also as people with color blindness see it.
  After a change to the site, run `just accessibility`. The theme follows normal-form's.
- Write simple, modest sentences that stay true over time, in American English.
- A plot of an unsatisfiable CNF always has its unsatisfiable core highlighted.
- Annotate every variable, parameter and return type. Make every `bool` parameter
  keyword-only. 100% branch coverage is required.
