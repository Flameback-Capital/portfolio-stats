import statistics
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import ROUND_HALF_EVEN, Context, Decimal

DECIMAL_CONTEXT = Context(prec=28, rounding=ROUND_HALF_EVEN)

_ZERO = Decimal(0)
_DAYS_PER_YEAR = Decimal(365)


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
    def percent_change(inseries: list[PriceSeries]) -> list[PriceSeries]:
        result: list[PriceSeries] = []
        for i in range(len(inseries) - 1):
            curr = inseries[i]
            prev = inseries[i + 1]
            new_value = curr.value / prev.value - 1 if prev.value != 0 else _ZERO
            result.append(PriceSeries(timestamp=curr.timestamp, value=new_value))
        return result

    @staticmethod
    def absolute_returns(inseries: list[PriceSeries]) -> Decimal:
        if len(inseries) == 0:
            return _ZERO
        first = inseries[0]
        last = inseries[-1]
        if last.value == 0:
            return _ZERO
        return first.value / last.value - 1

    @staticmethod
    def annualized_returns(inseries: list[PriceSeries], days: int) -> Decimal:
        if len(inseries) == 0 or days == 0:
            return _ZERO
        total_return = FinanceStatics.absolute_returns(inseries)
        if total_return <= -1:
            return Decimal("-Infinity")
        exponent = _DAYS_PER_YEAR / Decimal(days)
        return (1 + total_return) ** exponent - 1

    @staticmethod
    def n_day_returns(inseries: list[PriceSeries], days: int) -> Decimal:
        if len(inseries) == 0 or days == 0:
            return _ZERO
        first = inseries[0]
        cutoff_time = first.timestamp - timedelta(days=days)
        filtered_list = [point for point in inseries if point.timestamp >= cutoff_time]
        return FinanceStatics.absolute_returns(filtered_list)

    @staticmethod
    def mean(inseries: list[PriceSeries]) -> Decimal:
        if len(inseries) == 0:
            return _ZERO
        return statistics.mean(point.value for point in inseries)

    @staticmethod
    def variance(inseries: list[PriceSeries]) -> Decimal:
        changes = FinanceStatics.percent_change(inseries)
        if len(changes) < 2:
            return _ZERO
        return statistics.variance(change.value for change in changes)

    @staticmethod
    def std_dev(inseries: list[PriceSeries]) -> Decimal:
        return FinanceStatics.variance(inseries).sqrt()

    @staticmethod
    def annualized_std_dev(inseries: list[PriceSeries]) -> Decimal:
        return FinanceStatics.std_dev(inseries) * _DAYS_PER_YEAR.sqrt()

    @staticmethod
    def max_drawdown(inseries: list[PriceSeries]) -> Decimal:
        drawdown_pct = _ZERO
        if len(inseries) == 0:
            return drawdown_pct
        running_peak = inseries[-1].value
        for point in reversed(inseries):
            running_peak = max(running_peak, point.value)
            drawdown_pct = min(drawdown_pct, point.value / running_peak - 1)
        return drawdown_pct

    @staticmethod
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
