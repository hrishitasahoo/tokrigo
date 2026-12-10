import random

from items import Cargo, ITEM_POINTS, SPAWN_WEIGHTS, random_item_kind


def test_points_match_the_rules():
    assert ITEM_POINTS == {"veggies": 10, "bread": 15, "milk": 20, "eggs": 30}


def test_score_adds_up_safe_items():
    cargo = Cargo()
    for kind in ("veggies", "bread", "milk", "eggs"):
        cargo.add(kind)
    assert cargo.score() == 75
    assert cargo.collected() == 4


def test_breaking_removes_points_but_keeps_count():
    cargo = Cargo()
    for _ in range(6):
        cargo.add("eggs")
    broken = cargo.break_some(random.Random(1))
    assert broken == 2
    assert len(cargo.broken) == 2
    assert cargo.score() == 4 * 30
    assert cargo.collected() == 6


def test_break_with_one_item_breaks_it():
    cargo = Cargo()
    cargo.add("milk")
    assert cargo.break_some() == 1
    assert cargo.score() == 0


def test_break_with_empty_cargo_does_nothing():
    assert Cargo().break_some() == 0


def test_random_kind_is_known():
    rng = random.Random(3)
    for _ in range(50):
        assert random_item_kind(rng) in SPAWN_WEIGHTS
