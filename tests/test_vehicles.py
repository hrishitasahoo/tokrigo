import random

from vehicles import (LANE_COUNT, Cow, Van, Vehicle, can_move_to, find_vehicle_ahead,
                      horn_move, lane_x, make_wave, next_safe_lane)


def test_van_stays_inside_the_road():
    van = Van()
    for _ in range(5):
        van.move(-1)
    assert van.lane == 0
    for _ in range(5):
        van.move(1)
    assert van.lane == LANE_COUNT - 1


def test_van_slides_to_new_lane():
    van = Van()
    van.move(1)
    van.update(0.01)
    assert lane_x(1) < van.x < lane_x(2)
    van.update(0.5)
    assert van.x == lane_x(2)


def test_wave_always_leaves_the_safe_lane_free():
    rng = random.Random(7)
    for _ in range(200):
        safe = rng.randrange(LANE_COUNT)
        wave = make_wave(safe, rng, fill_chance=1.0)
        assert all(v.lane != safe for v in wave)
        assert len(wave) == LANE_COUNT - 1


def test_next_safe_lane_moves_at_most_one_lane():
    rng = random.Random(2)
    lane = 1
    for _ in range(100):
        new = next_safe_lane(lane, rng)
        assert abs(new - lane) <= 1 and 0 <= new < LANE_COUNT
        lane = new


def test_vehicle_hitbox_overlap():
    van = Van()
    near = Vehicle("auto", 1, van.y)
    far = Vehicle("auto", 1, 100)
    assert van.hitbox.colliderect(near.hitbox)
    assert not van.hitbox.colliderect(far.hitbox)


def test_find_vehicle_ahead_picks_closest_in_same_lane():
    vehicles = [Vehicle("auto", 1, 100), Vehicle("auto", 1, 300),
                Vehicle("auto", 0, 400), Vehicle("bus", 1, 600)]
    assert find_vehicle_ahead(vehicles, 1, 500) is vehicles[1]
    assert find_vehicle_ahead(vehicles, 2, 500) is None


def test_horn_moves_vehicle_to_a_free_lane():
    car = Vehicle("auto", 1, 300)
    assert horn_move(car, [car], None, random.Random(1))
    assert car.lane in (0, 2)


def test_horn_does_nothing_when_both_sides_are_blocked():
    car = Vehicle("auto", 1, 300)
    vehicles = [car, Vehicle("bus", 0, 300), Vehicle("bus", 2, 300)]
    assert not horn_move(car, vehicles)
    assert car.lane == 1


def test_horn_will_not_move_into_the_cow():
    car = Vehicle("auto", 0, 300)
    cow = Cow(1)
    cow.x, cow.y = lane_x(1), 300
    assert not can_move_to(car, 1, [car], cow)


def test_cow_walks_across_and_leaves():
    cow = Cow(1)
    start_x = cow.x
    cow.update(1.0, 100)
    assert cow.x > start_x and not cow.is_gone()
    for _ in range(30):
        cow.update(1.0, 100)
    assert cow.is_gone()
