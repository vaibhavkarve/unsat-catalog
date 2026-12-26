# Agent instructions

The data is the point of this repository. Keep the code small: only what is needed to
generate the data, and to read it.

- One pull request per change.
- After every change run `just lint`, `just typecheck` and `just test`.
- `src/unsat_catalogue/` uses only the standard library. Only `scripts/generate.py` and the
  tests may import normal-form, which is installed from PyPI only.
- Don't edit `data/*.jsonl` by hand. Run `just generate`.
- There are two versions. The data's is in `data/VERSION` and `unsat_catalogue.DATA_VERSION`,
  and the code's is in `pyproject.toml`. A change to `data/` must raise the data version.
  The data stays at 0.0.x until it is stable; until then an `id` may change.
- Annotate every variable, parameter and return type. Make every `bool` parameter
  keyword-only. 100% branch coverage is required.
