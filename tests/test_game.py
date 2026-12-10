import random

import pygame
import pytest

import game as game_module
from game import Game
from items import Item
from vehicles import Vehicle


@pytest.fixture
def game(tmp_path):
    pygame.init()
    g = Game(pygame.Surface((400, 600)), tmp_path / "t.db", random.Random(5))
    g.start_run()
    return g


def press(g, key):
    g.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key))


def click(g, button):
    pos = button.rect.center
    g.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))


def test_start_game_button_starts_a_run(game):
    game.set_state("start")
    click(game, game.buttons["start"][0])
    assert game.state == "playing"


def test_instructions_button_and_back_button(game):
    game.set_state("start")
    click(game, game.buttons["start"][1])
    assert game.state == "instructions"
    click(game, game.buttons["instructions"][0])
    assert game.state == "start"


def test_menu_works_with_the_keyboard(game):
    game.set_state("start")
    press(game, pygame.K_DOWN)
    press(game, pygame.K_RETURN)
    assert game.state == "instructions"
    press(game, pygame.K_ESCAPE)
    assert game.state == "start"
    press(game, pygame.K_RETURN)
    assert game.state == "playing"


def test_hovering_selects_a_button(game):
    game.set_state("start")
    pos = game.buttons["start"][1].rect.center
    game.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=pos))
    assert game.selected == 1


def test_game_over_buttons(game):
    game.health = 0
    game.update(0.016)
    assert game.state == "over"
    click(game, game.buttons["over"][1])
    assert game.state == "start"
    game.health = 0
    game.state = "over"
    click(game, game.buttons["over"][0])
    assert game.state == "playing" and game.health == game_module.MAX_HEALTH


def test_escape_pauses_then_returns_to_menu(game):
    press(game, pygame.K_ESCAPE)
    assert game.state == "paused"
    press(game, pygame.K_ESCAPE)
    assert game.state == "start"


def test_instruction_rows_cover_every_help_topic(game):
    icons = [icon for icon, _, _ in game.help_rows]
    assert icons == ["arrows", "veggies", "heart", "horn", "chai", "bubble"]


def test_start_screen_needs_space(game):
    game.state = "start"
    press(game, pygame.K_r)
    assert game.state == "start"
    press(game, pygame.K_SPACE)
    assert game.state == "playing"


def test_pause_stops_the_world(game):
    press(game, pygame.K_p)
    assert game.state == "paused"
    before = game.time
    game.update(0.5)
    assert game.time == before
    press(game, pygame.K_p)
    assert game.state == "playing"


def test_collecting_items_raises_score(game):
    for kind, points in (("veggies", 10), ("bread", 15), ("milk", 20), ("eggs", 30)):
        game.items = [Item(kind, game.van.lane, game.van.y)]
        game.pick_up_items()
        assert game.items == []
    assert game.score == 75


def test_crash_breaks_items_and_costs_health(game):
    for _ in range(6):
        game.cargo.add("eggs")
    game.vehicles = [Vehicle("auto", game.van.lane, game.van.y)]
    game.check_crashes()
    assert game.health == game_module.MAX_HEALTH - game_module.CRASH_DAMAGE
    assert len(game.cargo.broken) == 2
    assert game.score == 4 * 30


def test_bubble_wrap_protects_cargo_once(game):
    game.cargo.add("milk")
    game.cargo.add("milk")
    game.collect("bubble")
    game.vehicles = [Vehicle("bus", game.van.lane, game.van.y)]
    game.check_crashes()
    assert game.cargo.broken == [] and game.bubble is False
    game.invulnerable = 0
    game.vehicles = [Vehicle("bus", game.van.lane, game.van.y)]
    game.check_crashes()
    assert len(game.cargo.broken) == 1


def test_no_double_crash_while_invulnerable(game):
    game.vehicles = [Vehicle("auto", game.van.lane, game.van.y)]
    game.check_crashes()
    game.vehicles = [Vehicle("auto", game.van.lane, game.van.y)]
    game.check_crashes()
    assert game.health == game_module.MAX_HEALTH - game_module.CRASH_DAMAGE


def test_chai_slows_traffic_for_five_seconds(game):
    normal = game.current_speed()
    game.collect("chai")
    assert game.current_speed() == pytest.approx(normal * 0.5)
    game.tick_timers(5.1)
    assert game.current_speed() == pytest.approx(normal)


def test_horn_has_a_cooldown(game):
    game.vehicles = [Vehicle("auto", game.van.lane, 300)]
    game.honk()
    assert game.vehicles[0].lane != game.van.lane
    game.vehicles = [Vehicle("auto", game.van.lane, 300)]
    game.honk()
    assert game.vehicles[0].lane == game.van.lane
    game.tick_timers(game_module.HORN_COOLDOWN + 0.1)
    game.honk()
    assert game.vehicles[0].lane != game.van.lane


def test_speed_grows_but_has_a_limit(game):
    start = game.current_speed()
    game.time = 30
    assert game.current_speed() > start
    game.time = 10_000
    assert game.current_speed() == game_module.MAX_SPEED


def test_game_over_saves_score_and_restart_works(game):
    game.cargo.add("eggs")
    game.health = 0
    game.update(0.016)
    assert game.state == "over"
    assert game.top[0][0] == 30
    press(game, pygame.K_r)
    assert game.state == "playing" and game.health == game_module.MAX_HEALTH


def test_a_long_run_never_blocks_every_lane(tmp_path):
    g = Game(pygame.Surface((400, 600)), tmp_path / "t.db", random.Random(11))
    g.start_run()
    g.van.lane = 1
    for _ in range(3600):
        g.update(1 / 60)
        g.health = 100
        rows = {}
        for v in g.vehicles:
            rows.setdefault(round(v.y), set()).add(v.lane)
        assert all(len(lanes) < 3 for lanes in rows.values())


def test_every_screen_can_be_drawn(game):
    game.state = "start"
    game.draw()
    game.start_run()
    game.draw()
    game.state = "instructions"
    game.draw()
    game.state = "paused"
    game.draw()
    game.state = "over"
    game.draw()
