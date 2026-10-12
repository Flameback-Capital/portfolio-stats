# portfolio-stats

Financial statistics for price series, computed with exact decimal arithmetic.

All calculations use `decimal.Decimal` (never binary `float`), so returns, volatility,
drawdowns, and ratios are free from floating-point representation error.

## Requirements

- Python 3.13+
- [uv](https://docs.astral.sh/uv/) (recommended)

## Installation

```bash
uv sync
```

## Usage

Price series are **newest-first**: `series[0]` is the most recent observation and the
last element is the oldest.

```python
from datetime import datetime
from decimal import Decimal

from portfolio_stats import FinanceStatics, PriceSeries

series = [
    PriceSeries(timestamp=datetime(2024, 1, 3), value=Decimal("110.25")),
    PriceSeries(timestamp=datetime(2024, 1, 2), value=Decimal("105.50")),
    PriceSeries(timestamp=datetime(2024, 1, 1), value=Decimal("100")),
]

FinanceStatics.absolute_returns(series)              # Decimal('0.1025')
FinanceStatics.annualized_returns(series, days=365)  # Decimal(...)
FinanceStatics.mean(series)                          # Decimal('105.25')
FinanceStatics.variance(series)                      # Decimal(...)
FinanceStatics.std_dev(series)                       # Decimal(...)
FinanceStatics.annualized_std_dev(series)            # Decimal(...)
FinanceStatics.max_drawdown(series)                  # Decimal('0')
FinanceStatics.sharpe_ratio(series, days=365, risk_free_rate=Decimal("0.02"))
FinanceStatics.n_day_returns(series, days=2)         # Decimal(...)
```

`PriceSeries.value` must be a `Decimal`; the dataclass stores it as given and does not
coerce other types.

`percent_change` returns a list of `PriceSeries` whose values are the period-over-period
returns:

```python
FinanceStatics.percent_change(series)
# [PriceSeries(..., value=Decimal('0.045023...')), ...]
```

## Semantics

- Empty series return `Decimal(0)` from every statistic; `percent_change` returns `[]`.
- `days == 0` returns `Decimal(0)` for the day-based methods.
- A total loss (`total_return <= -1`) annualizes to `Decimal("-Infinity")`.
- A series with fewer than 3 points yields `Decimal(0)` variance / standard deviation.

## Development

```bash
uv run pytest -q       # tests
uv run ruff check .    # lint
uv run ruff format .   # format
uv run ty check        # type check
```

## License

See the repository for license information.
