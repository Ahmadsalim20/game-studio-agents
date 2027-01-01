"""roll_dice: NdM+K expressions."""

import pytest


@pytest.mark.parametrize("expression", ["", "d6", "2d", "2x6", "2d6+", "abc", "2d6*3"])
def test_invalid_expression(tools, expression):
    assert tools.roll_dice(expression)["status"] == "error"


@pytest.mark.parametrize("expression", ["0d6", "101d6", "1d1", "1d1001"])
def test_out_of_bounds(tools, expression):
    assert tools.roll_dice(expression)["status"] == "error"


@pytest.mark.parametrize(
    "expression, low, high",
    [("1d20", 1, 20), ("2d6+3", 5, 15), ("3d6 - 2", 1, 16), (" 1d2 ", 1, 2)],
)
def test_results_stay_in_range(tools, expression, low, high):
    result = tools.roll_dice(expression, times=500)
    assert result["status"] == "success"
    assert low <= result["min"] <= result["mean"] <= result["max"] <= high
    assert all(low <= r <= high for r in result["results"])


def test_only_first_twenty_results_are_returned(tools):
    result = tools.roll_dice("1d6", times=100)
    assert len(result["results"]) == 20


@pytest.mark.parametrize("times, expected", [(0, 1), (-5, 1), (3, 3)])
def test_times_is_clamped_low(tools, times, expected):
    assert len(tools.roll_dice("1d6", times=times)["results"]) == expected


def test_mean_of_many_rolls_is_close_to_expected(tools):
    # 2d6 has an expected value of 7.
    assert tools.roll_dice("2d6", times=1000)["mean"] == pytest.approx(7, abs=0.3)
