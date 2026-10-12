import math
import statistics
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True, slots=True)
class PriceSeries:
    timestamp: datetime
    value: float

    def asdict(self) -> dict:
        return {
            "Timestamp": self.timestamp.timestamp(),
            "Value": self.value,
        }


class FinanceStatics:
    @staticmethod
    def percent_change(inseries: list[PriceSeries]) -> list[PriceSeries]:
        result: list[PriceSeries] = []
        for i in range(len(inseries) - 1):
            curr = inseries[i]
            prev = inseries[i + 1]
            result.append(
                PriceSeries(
                    timestamp=curr.timestamp,
                    value=(curr.value / prev.value - 1) if prev.value != 0 else 0,
                )
            )
        return result

    @staticmethod
    def absolute_returns(inseries: list[PriceSeries]) -> float:
        if len(inseries) == 0:
            return 0
        first = inseries[0]
        last = inseries[-1]
        if last.value == 0:
            return 0
        return first.value / last.value - 1

    @staticmethod
    def annualized_returns(inseries: list[PriceSeries], days: int) -> float:
        if len(inseries) == 0 or days == 0:
            return 0
        total_return = FinanceStatics.absolute_returns(inseries)
        if total_return <= -1:
            return float("-inf")
        return math.pow(1 + total_return, 365 / days) - 1

    @staticmethod
    def n_day_returns(inseries: list[PriceSeries], days: int) -> float:
        if len(inseries) == 0 or days == 0:
            return 0
        first = inseries[0]
        cutoff_time = first.timestamp - timedelta(days=days)
        filtered_list = list(filter(lambda s: s.timestamp >= cutoff_time, inseries))
        return FinanceStatics.absolute_returns(filtered_list)

    @staticmethod
    def mean(inseries: list[PriceSeries]) -> float:
        if len(inseries) == 0:
            return 0
        return statistics.mean(s.value for s in inseries)

    @staticmethod
    def variance(inseries: list[PriceSeries]) -> float:
        changes = FinanceStatics.percent_change(inseries)
        if len(changes) == 0:
            return 0
        return statistics.variance(change.value for change in changes)

    @staticmethod
    def std_dev(inseries: list[PriceSeries]) -> float:
        return math.sqrt(FinanceStatics.variance(inseries))

    @staticmethod
    def annualized_std_dev(inseries: list[PriceSeries]) -> float:
        return FinanceStatics.std_dev(inseries) * math.sqrt(365)

    @staticmethod
    def max_drawdown(inseries: list[PriceSeries]) -> float:
        drawdown_pct = 0.0
        if len(inseries) == 0:
            return drawdown_pct
        running_peak = inseries[-1].value
        for point in reversed(inseries):
            running_peak = max(running_peak, point.value)
            drawdown_pct = min(drawdown_pct, point.value / running_peak - 1)
        return drawdown_pct

    @staticmethod
    def sharpe_ratio(
        inseries: list[PriceSeries], days: int, risk_free_rate: float
    ) -> float:
        if len(inseries) == 0 or days == 0:
            return 0
        annual_returns = FinanceStatics.annualized_returns(inseries, days)
        annual_std_dev = FinanceStatics.annualized_std_dev(inseries)
        return (
            (annual_returns - risk_free_rate) / annual_std_dev
            if annual_std_dev != 0
            else 0
        )
