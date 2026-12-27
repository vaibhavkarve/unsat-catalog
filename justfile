# Run `just` to list the recipes. Install just with `uv tool install rust-just`.

set shell := ["bash", "-uc"]

# List all recipes.
list:
    @just --list

# Lint, check formatting, and check that every variable has a type annotation.
lint:
    uv run ruff check .
    uv run ruff format --check .
    uv run pytest tests/test_variable_annotations.py --no-cov -q

# Fix lint issues and reformat.
fmt:
    uv run ruff check --fix .
    uv run ruff format .

# Typecheck with ty.
typecheck:
    uv run ty check

# Test on the oldest and newest supported Python versions.
test:
    uv run --isolated --python 3.11 pytest
    uv run --isolated --python 3.14 pytest

# Rewrite data/ (needs normal-form, and takes about a minute).
generate:
    uv run python scripts/generate.py

# Build the SQLite database into dist/.
bundle:
    uv run python -m unsat_catalog.bundle data dist
# Time the generation of data/, and estimate 5 variables (about 10 minutes).
benchmark:
    uv run python scripts/benchmark.py
    just figures

# Count the entries with clauses of at most 3 literals (about 10 minutes on 4 cores).
count:
    uv run python scripts/count.py
    just figures

# Redraw the figures of the docs.
figures:
    uv run python docs/assets/figures/generate.py

# Check every page of the docs for accessibility, in a browser. The first time, run
# `uv run playwright install chromium`.
accessibility:
    uv run mkdocs build --strict
    uv run python -m checks.accessibility site

# Serve the docs on localhost.
docs:
    uv run mkdocs serve

