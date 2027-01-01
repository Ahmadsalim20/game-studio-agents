"""analyze_unit_balance: DPS and cost efficiency of a unit list."""

import pytest


def by_name(result):
    return {unit["name"]: unit for unit in result["units"]}


def test_docstring_example(tools):
    result = tools.analyze_unit_balance("محارب,120,15,1.0,100\nرامي,70,12,1.5,90")
    assert result["status"] == "success"
    units = by_name(result)
    assert units["محارب"]["dps"] == 15.0
    assert units["رامي"]["dps"] == 18.0
    assert units["محارب"]["power"] == pytest.approx((120 * 15) ** 0.5, abs=0.01)


def test_equal_units_are_balanced(tools):
    result = tools.analyze_unit_balance("a,100,10,1,100\nb,100,10,1,100")
    for unit in result["units"]:
        assert unit["vs_average"] == 1.0
        assert unit["verdict"] == "متوازنة"


def test_outliers_are_flagged(tools):
    csv = "cheap,100,10,1,50\nnormal,100,10,1,100\nnormal2,100,10,1,100\npricey,100,10,1,200"
    units = by_name(tools.analyze_unit_balance(csv))
    assert units["cheap"]["verdict"] == "قوية جداً"
    assert units["normal"]["verdict"] == "متوازنة"
    assert units["pricey"]["verdict"] == "ضعيفة"


def test_header_and_bad_lines_are_skipped(tools):
    csv = "name,hp,damage,speed,cost\na,100,10,1,100\nbroken line\nb,1,2,3\nc,x,1,1,1\nd,100,10,1,100"
    names = [u["name"] for u in tools.analyze_unit_balance(csv)["units"]]
    assert names == ["a", "d"]


def test_whitespace_around_values_is_ignored(tools):
    result = tools.analyze_unit_balance("  a , 100 , 10 , 1 , 100  \n")
    assert by_name(result)["a"]["dps"] == 10.0


def test_zero_cost_has_no_efficiency(tools):
    units = by_name(tools.analyze_unit_balance("free,100,10,1,0\npaid,100,10,1,100"))
    assert units["free"]["power_per_cost"] is None
    assert "verdict" not in units["free"]
    assert units["paid"]["verdict"] == "متوازنة"


@pytest.mark.parametrize("csv", ["", "   ", "nonsense", "free,100,10,1,0"])
def test_no_valid_rows_is_an_error(tools, csv):
    assert tools.analyze_unit_balance(csv)["status"] == "error"
