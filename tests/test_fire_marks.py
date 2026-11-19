"""Fire dots on the map: colour and size from heat, spread and age."""

from core.fire_marks import COLORS, MAX_DOT, MIN_DOT, dot_size, fire_level, fire_mark


def test_small_new_fire_is_yellow():
    assert fire_level(2.0, 1, hours_ago=3) == "small"


def test_hot_or_spreading_fire_is_orange():
    assert fire_level(15.0, 1, hours_ago=3) == "medium"
    assert fire_level(2.0, 3, hours_ago=3) == "medium"


def test_big_fire_is_red():
    assert fire_level(60.0, 1, hours_ago=3) == "large"
    assert fire_level(5.0, 8, hours_ago=3) == "large"


def test_old_fire_is_one_step_calmer():
    assert fire_level(60.0, 1, hours_ago=30) == "medium"
    assert fire_level(2.0, 1, hours_ago=30) == "small"


def test_size_grows_with_heat_and_spread_within_limits():
    assert dot_size(0.0, 1) == MIN_DOT
    assert dot_size(5.0, 1) < dot_size(50.0, 1)
    assert dot_size(5.0, 1) < dot_size(5.0, 4)
    assert dot_size(10_000.0, 100) == MAX_DOT


def test_mark_fields():
    mark = fire_mark(60.0, 2, hours_ago=2)
    assert mark["color"] == COLORS["large"]
    assert mark["opacity"] == 1.0
    assert fire_mark(60.0, 2, hours_ago=48)["opacity"] < 1.0
