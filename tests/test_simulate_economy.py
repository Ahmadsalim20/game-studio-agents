"""simulate_economy: player gold over a number of days."""

import pytest


def test_steady_income_without_variance_is_exact(tools):
    result = tools.simulate_economy(
        starting_gold=0, income_per_day=10, income_variance=0,
        daily_costs=0, item_price=50, days=30, runs=10,
    )
    assert result == {
        "avg_final_gold": 300.0,
        "bankruptcy_rate": 0.0,
        "can_afford_item_rate": 1.0,
        "avg_day_to_afford_item": 5.0,
    }


def test_costs_above_income_always_go_broke(tools):
    result = tools.simulate_economy(0, 5, 0, 10, 1000, days=10, runs=20)
    assert result["bankruptcy_rate"] == 1.0
    assert result["avg_final_gold"] == -50.0


def test_item_never_affordable(tools):
    result = tools.simulate_economy(0, 1, 0, 0, 1000, days=10, runs=5)
    assert result["can_afford_item_rate"] == 0.0
    assert result["avg_day_to_afford_item"] is None


def test_variance_stays_inside_its_band(tools):
    # Income 100 +-20% for 10 days, no costs: final gold between 800 and 1200.
    result = tools.simulate_economy(0, 100, 0.2, 0, 10**9, days=10, runs=300)
    assert 800 <= result["avg_final_gold"] <= 1200
    assert result["avg_final_gold"] == pytest.approx(1000, abs=30)


def test_days_are_clamped(tools):
    capped = tools.simulate_economy(0, 1, 0, 0, 10**9, days=10_000, runs=1)
    assert capped["avg_final_gold"] == 365.0
    at_least_one = tools.simulate_economy(0, 1, 0, 0, 10**9, days=0, runs=1)
    assert at_least_one["avg_final_gold"] == 1.0
