# AGENTS.md

## Repository

`portfolio-stats` — a small Python library (`portfolio_stats`) that computes financial statistics over price series using `decimal.Decimal` exclusively. src-layout: code in `src/portfolio_stats/`, tests in `tests/`. Managed with `uv` (`uv.lock` committed); Python is pinned to 3.14 in `.python-version` (`requires-python = ">=3.13"`).

## Commands

Run from the repo root:

```bash
uv run pytest -q          # all tests
uv run ruff check         # lint
uv run ruff check --fix   # lint (rewrites files)
uv run ruff format        # format
uv run ty check           # typecheck
```

There is no Makefile, tox, or CI.

## Tooling gotchas

- `ruff` is scoped to `include = ["src/**/*.py"]`. `ruff check tests/` reports "No Python files found"; to lint tests pass an explicit file (`ruff check tests/test_main.py`) — directory traversal skips them.
- `ty check` has no scoping and also checks `tests/` — keep tests type-clean.
- The console script `portfolio-stats = "portfolio_stats:main"` is broken: `portfolio_stats.main` resolves to the module, not a callable.

## Domain invariants

- **Newest-first ordering.** `series[0]` is the most recent point; the last element is oldest. `absolute_returns` = `first/last`; `max_drawdown` seeds its peak from `series[-1]`; `n_day_returns` anchors its cutoff on `series[0].timestamp`.
- **Decimal only.** Never introduce float arithmetic. Empty/zero defaults are `Decimal(0)`.
- **`PriceSeries.value` is not enforced at runtime** — it is annotated `Decimal`, but the dataclass stores whatever it is given. Pass `Decimal` explicitly; tests use the `to_decimal` helper.
- **Edge semantics.** Empty series → `Decimal(0)` (`percent_change` → `[]`); `days == 0` → `Decimal(0)`; total loss (`total_return <= -1`) → `Decimal("-Infinity")`; `variance`/`std_dev` need ≥3 points, otherwise `Decimal(0)`.
- `PriceSeries.asdict()` returns `Value` as `str` and `Timestamp` as float unix seconds.
- `FinanceStatics` methods are static; call them on the class. `percent_change` currently lacks `@staticmethod` (works only via class access) — keep the pattern consistent.

## Tests

- One file, `tests/test_main.py`, grouped one class per method; helpers `make_series` (newest-first, one day apart) and `to_decimal`; fixed `BASE_TIME = datetime(2024, 1, 1)`.
- `pytest.approx` must receive a `Decimal` expected value when comparing `Decimal`s — a `float` expected raises (`float - Decimal`).
