import random

import pygame

from vehicles import (BLUE, BROWN, CREAM, GRASS, LIGHT_BLUE, ORANGE, OUTLINE, RED, WHITE,
                      centred_rect, lane_x, outlined_circle, outlined_ellipse,
                      outlined_polygon, outlined_rect)

ITEM_POINTS = {"veggies": 10, "bread": 15, "milk": 20, "eggs": 30}
POWER_UPS = ("chai", "bubble")


SPAWN_WEIGHTS = {"veggies": 30, "bread": 24, "milk": 18, "eggs": 10, "chai": 6, "bubble": 6}


def random_item_kind(rng=random):
    kinds = list(SPAWN_WEIGHTS)
    weights = list(SPAWN_WEIGHTS.values())
    return rng.choices(kinds, weights=weights)[0]


class Item:
    SIZE = 30

    def __init__(self, kind, lane, y):
        self.kind = kind
        self.x = lane_x(lane)
        self.y = y

    @property
    def rect(self):
        return centred_rect(self.SIZE, self.SIZE, self.x, self.y)

    def update(self, dt, speed):
        self.y += speed * dt

    def is_off_screen(self):
        return self.y > 640

    def draw(self, surface):
        DRAWERS[self.kind](surface, int(self.x), int(self.y))


class Cargo:
    def __init__(self):
        self.safe = []
        self.broken = []

    def add(self, kind):
        self.safe.append(kind)

    def break_some(self, rng=random):
        if not self.safe:
            return 0
        count = max(1, len(self.safe) // 3)
        for _ in range(count):
            kind = self.safe.pop(rng.randrange(len(self.safe)))
            self.broken.append(kind)
        return count

    def score(self):
        return sum(ITEM_POINTS[kind] for kind in self.safe)

    def collected(self):
        return len(self.safe) + len(self.broken)


def draw_veggies(surface, x, y):
    for dx, dy in ((-5, -12), (0, -15), (5, -12)):
        outlined_circle(surface, GRASS, (x + dx, y + dy), 4, 2)
    outlined_polygon(surface, ORANGE, [(x - 9, y - 9), (x + 9, y - 9), (x, y + 14)], 2)
    pygame.draw.line(surface, OUTLINE, (x - 4, y - 3), (x + 1, y - 3), 2)
    pygame.draw.line(surface, OUTLINE, (x - 2, y + 4), (x + 2, y + 4), 2)


def draw_bread(surface, x, y):
    outlined_rect(surface, (235, 175, 75), (x - 14, y - 9, 28, 18), 8, 2)
    for dx in (-7, 0, 7):
        pygame.draw.line(surface, (250, 220, 150), (x + dx - 2, y + 3), (x + dx + 2, y - 3), 2)


def draw_milk(surface, x, y):
    outlined_rect(surface, WHITE, (x - 8, y - 6, 16, 20), 2, 2)
    outlined_polygon(surface, BLUE, [(x - 8, y - 6), (x + 8, y - 6), (x + 4, y - 14),
                                     (x - 4, y - 14)], 2)
    pygame.draw.rect(surface, BLUE, (x - 6, y + 2, 12, 6))


def draw_eggs(surface, x, y):
    for dx, dy in ((-10, -3), (0, -6), (10, -3)):
        outlined_ellipse(surface, WHITE, (x + dx - 5, y + dy - 7, 10, 13), 2)
    outlined_rect(surface, BROWN, (x - 15, y - 1, 30, 12), 3, 2)


def draw_badge(surface, x, y):
    outlined_circle(surface, WHITE, (x, y), 16, 3)


def draw_chai(surface, x, y):
    draw_badge(surface, x, y)
    outlined_circle(surface, RED, (x, y), 11, 2)
    outlined_circle(surface, (150, 95, 50), (x, y), 7, 2)
    pygame.draw.circle(surface, CREAM, (x - 2, y - 2), 2)


def draw_bubble(surface, x, y):
    draw_badge(surface, x, y)
    for dx, dy in ((-6, -6), (6, -6), (-6, 6), (6, 6)):
        outlined_circle(surface, LIGHT_BLUE, (x + dx, y + dy), 5, 2)


DRAWERS = {
    "veggies": draw_veggies,
    "bread": draw_bread,
    "milk": draw_milk,
    "eggs": draw_eggs,
    "chai": draw_chai,
    "bubble": draw_bubble,
}
