# Decimal Financial Statistics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert `portfolio_stats` from `float` to `decimal.Decimal` arithmetic throughout, so `PriceSeries.value` and every statistic are exact Decimal values.

**Architecture:** A module-level `Decimal` context (`prec=28`, `ROUND_HALF_EVEN`) is applied to each public static method through a small `localcontext` decorator. `PriceSeries` stores a `Decimal` and coerces `int`/`float`/`str` inputs on construction. All `FinanceStatics` methods return `Decimal`; empty/zero defaults become `Decimal(0)`, total loss returns `Decimal("-Infinity")`, and the 2-point variance crash is fixed with a `< 2` guard.

**Tech Stack:** Python 3.14, stdlib `decimal`/`statistics`, pytest, ruff, ty.

**Spec:** `docs/superpowers/specs/2026-10-12-decimal-finance-stats-design.md`

---

## File Structure

- Modify: `src/portfolio_stats/main.py` — Decimal context, `PriceSeries` coercion, Decimal stat methods.
- Modify: `tests/test_main.py` — Decimal assertions, coercion tests, 2-point guard tests.
- Unchanged: `src/portfolio_stats/__init__.py` (already re-exports `FinanceStatics`, `PriceSeries`), `pyproject.toml` (pytest/ruff already configured).

This is a single cohesive, atomic refactor: `PriceSeries.value` is used by every method, so the tests and the module must switch to `Decimal` together to keep the suite green. Task 1 is therefore one RED→GREEN→commit cycle; Task 2 is the acceptance check.

---

### Task 1: Convert the module and test suite to Decimal

**Files:**
- Modify: `tests/test_main.py` (full replacement)
- Modify: `src/portfolio_stats/main.py` (full replacement)
- Test: `tests/test_main.py`

- [ ] **Step 1: Replace `tests/test_main.py` with the Decimal test suite**

Write the entire file with this content:

```python
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from portfolio_stats import FinanceStatics, PriceSeries

BASE_TIME = datetime(2024, 1, 1)


def make_series(values: list[int | float | str | Decimal]) -> list[PriceSeries]:
    """Build a newest-first PriceSeries with points one day apart.

    ``values[0]`` is the most recent observation; later entries are older.
    """
    return [
        PriceSeries(timestamp=BASE_TIME - timedelta(days=i), value=value)
        for i, value in enumerate(values)
    ]


class TestPriceSeries:
    def test_asdict_uses_unix_timestamp_and_string_value(self):
        point = PriceSeries(timestamp=BASE_TIME, value=Decimal("42.5"))

        assert point.asdict() == {
            "Timestamp": BASE_TIME.timestamp(),
            "Value": "42.5",
        }

    def test_coerces_int(self):
        assert PriceSeries(timestamp=BASE_TIME, value=100).value == Decimal("100")

    def test_coerces_float(self):
        assert PriceSeries(timestamp=BASE_TIME, value=100.25).value == Decimal("100.25")

    def test_coerces_str(self):
        assert PriceSeries(timestamp=BASE_TIME, value="100.25").value == Decimal("100.25")

    def test_keeps_decimal(self):
        value = PriceSeries(timestamp=BASE_TIME, value=Decimal("1.5")).value

        assert isinstance(value, Decimal)
        assert value == Decimal("1.5")

    def test_rejects_invalid_type(self):
        with pytest.raises(TypeError):
            PriceSeries(timestamp=BASE_TIME, value=object())


class TestPercentChange:
    def test_computes_return_against_previous_point(self):
        result = FinanceStatics.percent_change(make_series([110, 100, 90]))

        assert [p.timestamp for p in result] == [
            BASE_TIME,
            BASE_TIME - timedelta(days=1),
        ]
        assert [p.value for p in result] == pytest.approx(
            [Decimal("0.1"), Decimal(100) / Decimal(90) - 1]
        )
        assert all(isinstance(p.value, Decimal) for p in result)

    def test_zero_previous_value_yields_zero(self):
        result = FinanceStatics.percent_change(make_series([100, 0]))

        assert result[0].value == Decimal(0)

    def test_empty_series_returns_empty_list(self):
        assert FinanceStatics.percent_change([]) == []

    def test_single_point_returns_empty_list(self):
        assert FinanceStatics.percent_change(make_series([100])) == []


class TestAbsoluteReturns:
    def test_compares_newest_to_oldest(self):
        result = FinanceStatics.absolute_returns(make_series([110, 100, 90]))

        assert result == pytest.approx(Decimal(110) / Decimal(90) - 1)

    def test_returns_decimal(self):
        result = FinanceStatics.absolute_returns(make_series([110, 90]))

        assert isinstance(result, Decimal)

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.absolute_returns([]) == Decimal(0)

    def test_zero_oldest_value_returns_zero(self):
        assert FinanceStatics.absolute_returns(make_series([100, 0])) == Decimal(0)


class TestAnnualizedReturns:
    def test_single_year_return_is_unchanged(self):
        result = FinanceStatics.annualized_returns(make_series([110, 100]), days=365)

        assert result == pytest.approx(Decimal("0.1"))

    def test_compounds_over_multiple_years(self):
        result = FinanceStatics.annualized_returns(make_series([121, 100]), days=730)

        assert result == pytest.approx(Decimal("0.1"))

    def test_zero_days_returns_zero(self):
        assert FinanceStatics.annualized_returns(make_series([110, 100]), days=0) == Decimal(0)

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.annualized_returns([], days=365) == Decimal(0)

    def test_total_loss_is_negative_infinity(self):
        result = FinanceStatics.annualized_returns(make_series([0, 100]), days=365)

        assert result == Decimal("-Infinity")


class TestNDayReturns:
    def test_filters_points_inside_window(self):
        series = make_series([150, 140, 130, 120, 100])

        result = FinanceStatics.n_day_returns(series, days=2)

        assert result == pytest.approx(Decimal(150) / Decimal(130) - 1)

    def test_zero_days_returns_zero(self):
        assert FinanceStatics.n_day_returns(make_series([150, 140]), days=0) == Decimal(0)

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.n_day_returns([], days=2) == Decimal(0)


class TestMean:
    def test_averages_values(self):
        assert FinanceStatics.mean(make_series([1, 2, 3])) == Decimal(2)

    def test_returns_decimal(self):
        assert isinstance(FinanceStatics.mean(make_series([1, 2, 3])), Decimal)

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.mean([]) == Decimal(0)


class TestVariance:
    def test_variance_of_percent_changes(self):
        result = FinanceStatics.variance(make_series([110, 100, 100]))

        assert result == pytest.approx(Decimal("0.005"))

    def test_constant_series_has_zero_variance(self):
        assert FinanceStatics.variance(make_series([100, 100, 100])) == Decimal(0)

    def test_two_point_series_returns_zero(self):
        assert FinanceStatics.variance(make_series([110, 100])) == Decimal(0)

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.variance([]) == Decimal(0)


class TestStdDev:
    def test_square_root_of_variance(self):
        result = FinanceStatics.std_dev(make_series([110, 100, 100]))

        assert result == pytest.approx(Decimal("0.005").sqrt())

    def test_two_point_series_returns_zero(self):
        assert FinanceStatics.std_dev(make_series([110, 100])) == Decimal(0)

    def test_annualized_std_dev_scales_by_sqrt_365(self):
        result = FinanceStatics.annualized_std_dev(make_series([110, 100, 100]))

        assert result == pytest.approx(Decimal("0.005").sqrt() * Decimal(365).sqrt())


class TestMaxDrawdown:
    def test_reports_largest_peak_to_trough_drop(self):
        series = make_series([110, 90, 120, 100])

        result = FinanceStatics.max_drawdown(series)

        assert result == pytest.approx(Decimal(90) / Decimal(120) - 1)

    def test_monotonic_rise_has_no_drawdown(self):
        assert FinanceStatics.max_drawdown(make_series([120, 110, 100])) == Decimal(0)

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.max_drawdown([]) == Decimal(0)


class TestSharpeRatio:
    def test_ratio_of_excess_return_to_volatility(self):
        result = FinanceStatics.sharpe_ratio(
            make_series([110, 100, 100]), days=365, risk_free_rate=Decimal(0)
        )
        expected = Decimal("0.1") / (Decimal("0.005").sqrt() * Decimal(365).sqrt())

        assert result == pytest.approx(expected)

    def test_risk_free_equal_to_return_gives_zero(self):
        result = FinanceStatics.sharpe_ratio(
            make_series([110, 100, 100]), days=365, risk_free_rate=Decimal("0.1")
        )

        assert result == pytest.approx(Decimal(0))

    def test_zero_volatility_returns_zero(self):
        result = FinanceStatics.sharpe_ratio(
            make_series([121, 110, 100]), days=365, risk_free_rate=Decimal(0)
        )

        assert result == Decimal(0)

    def test_zero_days_returns_zero(self):
        result = FinanceStatics.sharpe_ratio(
            make_series([110, 100, 100]), days=0, risk_free_rate=Decimal(0)
        )

        assert result == Decimal(0)

    def test_empty_series_returns_zero(self):
        result = FinanceStatics.sharpe_ratio([], days=365, risk_free_rate=Decimal(0))

        assert result == Decimal(0)
```

- [ ] **Step 2: Run the test suite to verify it fails**

Run: `.venv/bin/pytest -q`
Expected: FAIL — float/Decimal type errors (`TypeError: unsupported operand type(s) for -: 'float' and 'decimal.Decimal'`), `TypeError` for `asdict` string assertion, and coercion failures. The point is that the new tests do not pass against the float module.

- [ ] **Step 3: Replace `src/portfolio_stats/main.py` with the Decimal implementation**

Write the entire file with this content:

```python
import functools
import statistics
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext

DECIMAL_CONTEXT = Context(prec=28, rounding=ROUND_HALF_EVEN)

_ONE = Decimal(1)
_ZERO = Decimal(0)
_DAYS_PER_YEAR = Decimal(365)


def _in_context(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        with localcontext(DECIMAL_CONTEXT):
            return func(*args, **kwargs)

    return wrapper


@dataclass(frozen=True, slots=True)
class PriceSeries:
    timestamp: datetime
    value: Decimal

    def __post_init__(self) -> None:
        value = self.value
        if isinstance(value, Decimal):
            return
        if not isinstance(value, bool) and isinstance(value, (int, float, str)):
            object.__setattr__(self, "value", Decimal(str(value)))
            return
        raise TypeError(
            "PriceSeries.value must be a Decimal, int, float, or str; "
            f"got {type(self.value).__name__}"
        )

    def asdict(self) -> dict:
        return {
            "Timestamp": self.timestamp.timestamp(),
            "Value": str(self.value),
        }


class FinanceStatics:
    @staticmethod
    @_in_context
    def percent_change(inseries: list[PriceSeries]) -> list[PriceSeries]:
        result: list[PriceSeries] = []
        for i in range(len(inseries) - 1):
            curr = inseries[i]
            prev = inseries[i + 1]
            new_value = curr.value / prev.value - _ONE if prev.value != 0 else _ZERO
            result.append(PriceSeries(timestamp=curr.timestamp, value=new_value))
        return result

    @staticmethod
    @_in_context
    def absolute_returns(inseries: list[PriceSeries]) -> Decimal:
        if len(inseries) == 0:
            return _ZERO
        first = inseries[0]
        last = inseries[-1]
        if last.value == 0:
            return _ZERO
        return first.value / last.value - _ONE

    @staticmethod
    @_in_context
    def annualized_returns(inseries: list[PriceSeries], days: int) -> Decimal:
        if len(inseries) == 0 or days == 0:
            return _ZERO
        total_return = FinanceStatics.absolute_returns(inseries)
        if total_return <= -_ONE:
            return Decimal("-Infinity")
        exponent = _DAYS_PER_YEAR / Decimal(days)
        return (_ONE + total_return) ** exponent - _ONE

    @staticmethod
    @_in_context
    def n_day_returns(inseries: list[PriceSeries], days: int) -> Decimal:
        if len(inseries) == 0 or days == 0:
            return _ZERO
        first = inseries[0]
        cutoff_time = first.timestamp - timedelta(days=days)
        filtered_list = [point for point in inseries if point.timestamp >= cutoff_time]
        return FinanceStatics.absolute_returns(filtered_list)

    @staticmethod
    @_in_context
    def mean(inseries: list[PriceSeries]) -> Decimal:
        if len(inseries) == 0:
            return _ZERO
        return statistics.mean(point.value for point in inseries)

    @staticmethod
    @_in_context
    def variance(inseries: list[PriceSeries]) -> Decimal:
        changes = FinanceStatics.percent_change(inseries)
        if len(changes) < 2:
            return _ZERO
        return statistics.variance(change.value for change in changes)

    @staticmethod
    @_in_context
    def std_dev(inseries: list[PriceSeries]) -> Decimal:
        return FinanceStatics.variance(inseries).sqrt()

    @staticmethod
    @_in_context
    def annualized_std_dev(inseries: list[PriceSeries]) -> Decimal:
        return FinanceStatics.std_dev(inseries) * _DAYS_PER_YEAR.sqrt()

    @staticmethod
    @_in_context
    def max_drawdown(inseries: list[PriceSeries]) -> Decimal:
        drawdown_pct = _ZERO
        if len(inseries) == 0:
            return drawdown_pct
        running_peak = inseries[-1].value
        for point in reversed(inseries):
            running_peak = max(running_peak, point.value)
            drawdown_pct = min(drawdown_pct, point.value / running_peak - _ONE)
        return drawdown_pct

    @staticmethod
    @_in_context
    def sharpe_ratio(
        inseries: list[PriceSeries], days: int, risk_free_rate: Decimal
    ) -> Decimal:
        if len(inseries) == 0 or days == 0:
            return _ZERO
        annual_returns = FinanceStatics.annualized_returns(inseries, days)
        annual_std_dev = FinanceStatics.annualized_std_dev(inseries)
        if annual_std_dev == 0:
            return _ZERO
        return (annual_returns - risk_free_rate) / annual_std_dev
```

- [ ] **Step 4: Run the test suite to verify it passes**

Run: `.venv/bin/pytest -q`
Expected: `40 passed`.

- [ ] **Step 5: Run lint, format, and type checks**

Run: `.venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/ty check`
Expected: `All checks passed!`, `... already formatted`, `All checks passed!`.

- [ ] **Step 6: Commit**

```bash
git add src/portfolio_stats/main.py tests/test_main.py
git commit -m "refactor: use Decimal for financial statistics"
```

---

### Task 2: Final acceptance verification

**Files:**
- Test: `tests/test_main.py` (read-only verification)

- [ ] **Step 1: Run the full test suite verbosely**

Run: `.venv/bin/pytest -v`
Expected: 40 passed, including `TestVariance::test_two_point_series_returns_zero`, `TestStdDev::test_two_point_series_returns_zero`, `TestAnnualizedReturns::test_total_loss_is_negative_infinity`, and the `PriceSeries` coercion tests.

- [ ] **Step 2: Confirm no float leaks remain in the module**

Run: `grep -n "float\|math\." src/portfolio_stats/main.py`
Expected: no output (the module imports neither `math` nor uses `float`).

- [ ] **Step 3: Confirm the acceptance checklist**

- `PriceSeries.value` is `Decimal` and stored as such after coercion.
- Every `FinanceStatics` method returns `Decimal` (type-assertion tests cover the sampled methods).
- `asdict()` returns `{"Timestamp": <float>, "Value": <str>}`.
- 2-point `variance` / `std_dev` return `Decimal(0)` instead of raising.
- Total loss returns `Decimal("-Infinity")`.
- `ruff check`, `ruff format --check`, and `ty check` are clean.

---

## Self-Review

- **Spec coverage:** Everything-as-Decimal (Task 1 Step 3) ✓; explicit module `Context` (Step 3, `DECIMAL_CONTEXT` + `_in_context`) ✓; total-loss `-Infinity` (Step 3 + `test_total_loss_is_negative_infinity`) ✓; coercion via `Decimal(str(value))` (Step 3 `__post_init__` + coercion tests) ✓; `asdict` Value as `str` (Step 3 + `test_asdict_uses_unix_timestamp_and_string_value`) ✓; 2-point variance guard (Step 3 `< 2` + two-point tests) ✓; tests rewritten (Step 1) ✓.
- **Placeholder scan:** No TBD/TODO; every code step contains complete file content and exact commands.
- **Type consistency:** Method names, parameters, and return types match the spec and are used consistently across tasks (`risk_free_rate: Decimal` in both implementation and tests).
