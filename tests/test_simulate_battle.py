"""simulate_battle: Monte Carlo battles between two units."""

import pytest


def battle(tools, a=None, b=None, runs=200):
    unit_a = {"hp": 100, "damage": 10, "speed": 1.0, "hit": 1.0}
    unit_b = {"hp": 100, "damage": 10, "speed": 1.0, "hit": 1.0}
    unit_a.update(a or {})
    unit_b.update(b or {})
    return tools.simulate_battle(
        "knight", unit_a["hp"], unit_a["damage"], unit_a["speed"], unit_a["hit"],
        "archer", unit_b["hp"], unit_b["damage"], unit_b["speed"], unit_b["hit"],
        runs=runs,
    )


def rates(result):
    return result["knight_win_rate"], result["archer_win_rate"], result["draw_rate"]


def test_rates_add_up_to_one(tools):
    result = battle(tools, b={"hit": 0.6, "speed": 1.3})
    assert sum(rates(result)) == pytest.approx(1.0, abs=0.002)
    assert result["runs"] == 200


def test_stronger_unit_always_wins_when_every_hit_lands(tools):
    result = battle(tools, a={"hp": 200})
    assert rates(result) == (1.0, 0.0, 0.0)


def test_mirror_match_with_sure_hits_is_a_draw(tools):
    # Both units strike on the same tick, so they fall together.
    result = battle(tools)
    assert rates(result) == (0.0, 0.0, 1.0)
    assert result["avg_duration_sec"] == pytest.approx(10, abs=0.1)


def test_no_hits_ends_in_a_draw_at_the_time_limit(tools):
    result = battle(tools, a={"hit": 0.0}, b={"hit": 0.0}, runs=3)
    assert result["draw_rate"] == 1.0
    assert result["avg_duration_sec"] == pytest.approx(600, abs=0.1)


def test_unit_with_no_hp_loses_at_once(tools):
    result = battle(tools, a={"hp": 0})
    assert rates(result) == (0.0, 1.0, 0.0)
    assert result["avg_duration_sec"] == 0


def test_kill_time_matches_damage_and_speed(tools):
    # 100 HP, 10 damage, 2 hits a second -> 10 hits -> 5 seconds.
    result = battle(tools, a={"speed": 2.0}, b={"damage": 0}, runs=5)
    assert result["knight_win_rate"] == 1.0
    assert result["avg_duration_sec"] == pytest.approx(5, abs=0.1)


def test_better_hit_chance_wins_more_often(tools):
    result = battle(tools, a={"hit": 0.9}, b={"hit": 0.5}, runs=2000)
    assert result["knight_win_rate"] > result["archer_win_rate"]


@pytest.mark.parametrize("runs, expected", [(0, 1), (-3, 1), (50000, 20000)])
def test_runs_is_clamped(tools, runs, expected):
    result = battle(tools, a={"hp": 10}, b={"hp": 10}, runs=runs)
    assert result["runs"] == expected


def test_zero_attack_speed_does_not_crash(tools):
    result = battle(tools, a={"speed": 0}, runs=5)
    assert result["archer_win_rate"] == 1.0


@pytest.mark.xfail(
    strict=True,
    reason="Known bug: the simulation moves in 0.05 s ticks and allows one attack "
    "per tick, so any attack speed above 20 hits a second is silently capped at 20.",
)
def test_attack_speed_above_twenty_is_not_capped(tools):
    # 40 hits a second for 1 damage against 40 HP should take 1 second.
    result = battle(tools, a={"hp": 10, "damage": 1, "speed": 40.0},
                    b={"hp": 40, "damage": 0}, runs=3)
    assert result["avg_duration_sec"] == pytest.approx(1.0, abs=0.1)
