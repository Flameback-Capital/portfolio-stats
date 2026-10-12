# Decimal-based Financial Statistics — Design

Date: 2026-10-12
Status: Approved

## Problem

`portfolio_stats` performs financial calculations using IEEE-754 `float`.
Binary floats cannot represent most decimal fractions exactly (e.g. `0.1`), so
returns, variances, and drawdowns accumulate representation error that is
unacceptable for financial reporting. `PriceSeries.value` and every statistic
derived from it must be exact decimal arithmetic.

## Goals

- `PriceSeries.value` is a `decimal.Decimal`.
- Every `FinanceStatics` method returns `Decimal` (no float leakage).
- A single, explicit module-level `Decimal` context controls precision and
  rounding.
- Fix the latent crash where a 2-point series raises `StatisticsError`.
- Preserve existing semantics: series are newest-first, empty inputs return
  zero, total loss (≤ −100%) yields negative infinity.

## Non-goals

- Changing the public shape of the API (method names, parameters, ordering).
- Introducing configurable per-call precision.
- Serialization beyond `PriceSeries.asdict`.

## Decisions

| Decision | Choice |
| --- | --- |
| Decimal scope | Everything is `Decimal` |
| Precision / rounding | Explicit module `Context(prec=28, rounding=ROUND_HALF_EVEN)` |
| Total-loss return | `Decimal("-Infinity")` |
| Value coercion | Accept `int` / `float` / `str` / `Decimal`, convert via `Decimal(str(value))` |
| `asdict` output | `Value` is `str`, `Timestamp` stays float unix seconds |
| 2-point variance | Return `Decimal(0)` instead of raising |

## Design

### Module context

```python
DECIMAL_CONTEXT = Context(prec=28, rounding=ROUND_HALF_EVEN)
```

A private decorator applies `DECIMAL_CONTEXT` to each public static method with
`decimal.localcontext(...)`, so calculations use the pinned context without
mutating the caller's thread-local global context.

### `PriceSeries`

- `value: Decimal`.
- `__post_init__` coerces `int`, `float`, `str`, and `Decimal` via
  `Decimal(str(value))`; raises `TypeError` for any other type. Because the
  dataclass is frozen, coercion uses `object.__setattr__`.
- `asdict()` returns `{"Timestamp": self.timestamp.timestamp(), "Value": str(self.value)}`.

### `FinanceStatics`

All returns are `Decimal`; empty/zero defaults are `Decimal(0)`.

- `percent_change` — `curr.value / prev.value - 1`, or `Decimal(0)` when the
  previous value is zero.
- `absolute_returns` — `first.value / last.value - 1`, or `Decimal(0)` for an
  empty series or a zero oldest value.
- `annualized_returns` — exponent `Decimal(365) / Decimal(days)`;
  `(Decimal(1) + total) ** exponent - 1`. Returns `Decimal("-Infinity")` when
  `total <= -1`; `Decimal(0)` for empty series or `days == 0`.
- `n_day_returns` — filters to points within the window, then delegates to
  `absolute_returns`.
- `mean` — `statistics.mean` over Decimal values.
- `variance` — sample variance of `percent_change` values via
  `statistics.variance`. Returns `Decimal(0)` when there are fewer than two
  changes (fixes the 2-point crash).
- `std_dev` — `variance(...).sqrt()`.
- `annualized_std_dev` — `std_dev * Decimal(365).sqrt()`.
- `max_drawdown` — Decimal running peak / trough comparison.
- `sharpe_ratio` — `risk_free_rate: Decimal`;
  `(annual_returns - risk_free_rate) / annualized_std_dev`, or `Decimal(0)`
  when the annualized standard deviation is zero, `days == 0`, or the series is
  empty.

### Tests

`tests/test_main.py` is rewritten to assert `Decimal` results, including:

- Type assertions that every method returns `Decimal`.
- `PriceSeries` coercion (int/float/str/Decimal) and `TypeError` on invalid
  input.
- The 2-point `variance` / `std_dev` / `sharpe_ratio` guard returning
  `Decimal(0)`.
- `Decimal("-Infinity")` for total loss.
- Existing numeric and edge-case behavior preserved.

## Testing strategy

Test-driven: update the test expectations first, watch them fail against the
float implementation, then convert the module and confirm green. `ruff check`,
`ruff format --check`, and `ty check` must stay clean.

## Risks

- `Decimal` `**` with a fractional exponent is context-rounded and not
  guaranteed correctly rounded; `prec=28` is ample for reporting.
- `Decimal("-Infinity")` propagates through `sharpe_ratio` when volatility is
  nonzero; callers must handle it. This mirrors the previous `float('-inf')`
  behavior.
