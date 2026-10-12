import math
from datetime import datetime, timedelta

import pytest

from portfolio_stats import FinanceStatics, PriceSeries

BASE_TIME = datetime(2024, 1, 1)


def make_series(values: list[float]) -> list[PriceSeries]:
    """Build a newest-first PriceSeries with points one day apart.

    ``values[0]`` is the most recent observation; later entries are older.
    """
    return [
        PriceSeries(timestamp=BASE_TIME - timedelta(days=i), value=value)
        for i, value in enumerate(values)
    ]


class TestPriceSeries:
    def test_asdict_uses_unix_timestamp_and_value(self):
        point = PriceSeries(timestamp=BASE_TIME, value=42.5)

        assert point.asdict() == {
            "Timestamp": BASE_TIME.timestamp(),
            "Value": 42.5,
        }


class TestPercentChange:
    def test_computes_return_against_previous_point(self):
        series = make_series([110, 100, 90])

        result = FinanceStatics.percent_change(series)

        assert [p.timestamp for p in result] == [
            BASE_TIME,
            BASE_TIME - timedelta(days=1),
        ]
        values = [p.value for p in result]
        assert values == pytest.approx([0.1, 100 / 90 - 1])

    def test_zero_previous_value_yields_zero(self):
        result = FinanceStatics.percent_change(make_series([100, 0]))

        assert result[0].value == 0

    def test_empty_series_returns_empty_list(self):
        assert FinanceStatics.percent_change([]) == []

    def test_single_point_returns_empty_list(self):
        assert FinanceStatics.percent_change(make_series([100])) == []


class TestAbsoluteReturns:
    def test_compares_newest_to_oldest(self):
        assert FinanceStatics.absolute_returns(make_series([110, 100, 90])) == (
            pytest.approx(110 / 90 - 1)
        )

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.absolute_returns([]) == 0

    def test_zero_oldest_value_returns_zero(self):
        assert FinanceStatics.absolute_returns(make_series([100, 0])) == 0


class TestAnnualizedReturns:
    def test_single_year_return_is_unchanged(self):
        result = FinanceStatics.annualized_returns(make_series([110, 100]), days=365)

        assert result == pytest.approx(0.1)

    def test_compounds_over_multiple_years(self):
        result = FinanceStatics.annualized_returns(make_series([121, 100]), days=730)

        assert result == pytest.approx(0.1)

    def test_zero_days_returns_zero(self):
        assert FinanceStatics.annualized_returns(make_series([110, 100]), days=0) == 0

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.annualized_returns([], days=365) == 0

    def test_total_loss_is_negative_infinity(self):
        result = FinanceStatics.annualized_returns(make_series([0, 100]), days=365)

        assert math.isinf(result)
        assert result < 0


class TestNDayReturns:
    def test_filters_points_inside_window(self):
        series = make_series([150, 140, 130, 120, 100])

        result = FinanceStatics.n_day_returns(series, days=2)

        assert result == pytest.approx(150 / 130 - 1)

    def test_zero_days_returns_zero(self):
        assert FinanceStatics.n_day_returns(make_series([150, 140]), days=0) == 0

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.n_day_returns([], days=2) == 0


class TestMean:
    def test_averages_values(self):
        assert FinanceStatics.mean(make_series([1, 2, 3])) == pytest.approx(2)

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.mean([]) == 0


class TestVariance:
    def test_variance_of_percent_changes(self):
        result = FinanceStatics.variance(make_series([110, 100, 100]))

        assert result == pytest.approx(0.005)

    def test_constant_series_has_zero_variance(self):
        assert FinanceStatics.variance(make_series([100, 100, 100])) == 0

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.variance([]) == 0


class TestStdDev:
    def test_square_root_of_variance(self):
        result = FinanceStatics.std_dev(make_series([110, 100, 100]))

        assert result == pytest.approx(math.sqrt(0.005))

    def test_annualized_std_dev_scales_by_sqrt_365(self):
        result = FinanceStatics.annualized_std_dev(make_series([110, 100, 100]))

        assert result == pytest.approx(math.sqrt(0.005) * math.sqrt(365))


class TestMaxDrawdown:
    def test_reports_largest_peak_to_trough_drop(self):
        series = make_series([110, 90, 120, 100])

        result = FinanceStatics.max_drawdown(series)

        assert result == pytest.approx(90 / 120 - 1)

    def test_monotonic_rise_has_no_drawdown(self):
        assert FinanceStatics.max_drawdown(make_series([120, 110, 100])) == 0

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.max_drawdown([]) == 0


class TestSharpeRatio:
    def test_ratio_of_excess_return_to_volatility(self):
        result = FinanceStatics.sharpe_ratio(
            make_series([110, 100, 100]), days=365, risk_free_rate=0
        )

        assert result == pytest.approx(0.07402332101976052)

    def test_risk_free_equal_to_return_gives_zero(self):
        result = FinanceStatics.sharpe_ratio(
            make_series([110, 100, 100]), days=365, risk_free_rate=0.1
        )

        assert result == pytest.approx(0)

    def test_zero_volatility_returns_zero(self):
        result = FinanceStatics.sharpe_ratio(
            make_series([121, 110, 100]), days=365, risk_free_rate=0
        )

        assert result == 0

    def test_zero_days_returns_zero(self):
        assert (
            FinanceStatics.sharpe_ratio(
                make_series([110, 100, 100]), days=0, risk_free_rate=0
            )
            == 0
        )

    def test_empty_series_returns_zero(self):
        assert FinanceStatics.sharpe_ratio([], days=365, risk_free_rate=0) == 0
