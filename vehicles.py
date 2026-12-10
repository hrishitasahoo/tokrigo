import random

import pygame


WIDTH = 400
HEIGHT = 600
LANE_COUNT = 3
LANE_WIDTH = 100
ROAD_LEFT = 50
ROAD_RIGHT = ROAD_LEFT + LANE_COUNT * LANE_WIDTH
SPAWN_Y = -80


OUTLINE = (83, 56, 71)
WHITE = (255, 255, 255)
CREAM = (250, 243, 205)
SKY = (113, 197, 207)
GRASS = (115, 191, 46)
GRASS_DARK = (84, 152, 32)
SIDEWALK = (222, 216, 149)
ROAD = (96, 104, 118)
YELLOW = (255, 213, 56)
ORANGE = (250, 140, 30)
RED = (226, 70, 60)
PINK = (240, 120, 150)
TEAL = (60, 170, 170)
BLUE = (70, 140, 210)
PURPLE = (150, 100, 190)
BROWN = (170, 110, 60)
BROWN_DARK = (120, 74, 40)
LIGHT_BLUE = (180, 225, 240)
GRAY = (170, 175, 185)


def lane_x(lane):
    return ROAD_LEFT + lane * LANE_WIDTH + LANE_WIDTH // 2


def slide(current, target, step):
    if abs(target - current) <= step:
        return target
    return current + step if target > current else current - step


def centred_rect(width, height, x, y):
    rect = pygame.Rect(0, 0, width, height)
    rect.center = (int(x), int(y))
    return rect


def outlined_rect(surface, color, rect, radius=6, width=3):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surface, color, rect, border_radius=radius)
    pygame.draw.rect(surface, OUTLINE, rect, width, border_radius=radius)


def outlined_circle(surface, color, center, radius, width=3):
    pygame.draw.circle(surface, color, center, radius)
    pygame.draw.circle(surface, OUTLINE, center, radius, width)


def outlined_ellipse(surface, color, rect, width=3):
    pygame.draw.ellipse(surface, color, rect)
    pygame.draw.ellipse(surface, OUTLINE, rect, width)


def outlined_polygon(surface, color, points, width=3):
    pygame.draw.polygon(surface, color, points)
    pygame.draw.polygon(surface, OUTLINE, points, width)


def draw_eyes(surface, cx, cy, gap, radius):
    for side in (-1, 1):
        centre = (cx + side * gap, cy)
        outlined_circle(surface, WHITE, centre, radius, 2)
        pygame.draw.circle(surface, OUTLINE, (centre[0], centre[1] - radius // 3),
                           max(2, radius // 2))


class Van:
    WIDTH = 42
    HEIGHT = 76
    SLIDE_SPEED = 700

    def __init__(self):
        self.lane = 1
        self.x = lane_x(1)
        self.y = 500

    def move(self, direction):
        self.lane = max(0, min(LANE_COUNT - 1, self.lane + direction))

    def update(self, dt):
        self.x = slide(self.x, lane_x(self.lane), self.SLIDE_SPEED * dt)

    @property
    def rect(self):
        return centred_rect(self.WIDTH, self.HEIGHT, self.x, self.y)

    @property
    def hitbox(self):
        return self.rect.inflate(-8, -10)

    def draw(self, surface, bubble=False):
        r = self.rect
        for wheel_y in (r.top + 8, r.bottom - 26):
            pygame.draw.rect(surface, OUTLINE, (r.left - 4, wheel_y, 8, 18), border_radius=2)
            pygame.draw.rect(surface, OUTLINE, (r.right - 4, wheel_y, 8, 18), border_radius=2)
        outlined_rect(surface, ORANGE, r, 9)
        outlined_rect(surface, LIGHT_BLUE, (r.left + 6, r.top + 7, r.width - 12, 18), 5, 2)
        draw_eyes(surface, r.centerx, r.top + 16, 8, 5)
        self.draw_basket(surface, r)
        if bubble:
            pygame.draw.ellipse(surface, OUTLINE, r.inflate(30, 30), 1)
            pygame.draw.ellipse(surface, WHITE, r.inflate(26, 26), 3)

    def draw_basket(self, surface, r):
        basket = pygame.Rect(r.left + 5, r.top + 31, r.width - 10, r.height - 38)
        outlined_rect(surface, BROWN, basket, 5)
        for y in (basket.top + 14, basket.top + 25):
            pygame.draw.line(surface, BROWN_DARK, (basket.left + 3, y), (basket.right - 4, y), 2)
        pygame.draw.line(surface, BROWN_DARK, (basket.centerx, basket.top + 8),
                         (basket.centerx, basket.bottom - 4), 2)
        outlined_circle(surface, GRASS, (basket.left + 8, basket.top + 6), 5, 2)
        outlined_circle(surface, RED, (basket.centerx + 1, basket.top + 4), 5, 2)
        outlined_circle(surface, YELLOW, (basket.right - 8, basket.top + 6), 5, 2)


VEHICLE_SIZES = {"auto": (44, 60), "bus": (58, 118), "scooter": (26, 50)}
KINDS = ["auto", "bus", "scooter"]
KIND_WEIGHTS = [4, 2, 3]


class Vehicle:
    SIDE_SPEED = 220

    def __init__(self, kind, lane, y):
        self.kind = kind
        self.lane = lane
        self.y = y
        self.width, self.height = VEHICLE_SIZES[kind]
        self.x = lane_x(lane)

    def rect_at(self, lane):
        return centred_rect(self.width, self.height, lane_x(lane), self.y)

    @property
    def rect(self):
        return centred_rect(self.width, self.height, self.x, self.y)

    @property
    def hitbox(self):
        return self.rect.inflate(-6, -6)

    def update(self, dt, speed):
        self.y += speed * dt
        self.x = slide(self.x, lane_x(self.lane), self.SIDE_SPEED * dt)

    def is_off_screen(self):
        return self.y - self.height / 2 > HEIGHT

    def draw(self, surface):
        if self.kind == "auto":
            self.draw_auto(surface)
        elif self.kind == "bus":
            self.draw_bus(surface)
        else:
            self.draw_scooter(surface)

    def draw_auto(self, surface):
        r = self.rect
        pygame.draw.rect(surface, OUTLINE, (r.centerx - 5, r.top - 3, 10, 10), border_radius=2)
        pygame.draw.rect(surface, OUTLINE, (r.left - 3, r.bottom - 20, 7, 16), border_radius=2)
        pygame.draw.rect(surface, OUTLINE, (r.right - 4, r.bottom - 20, 7, 16), border_radius=2)
        outlined_rect(surface, YELLOW, r, 10)
        outlined_rect(surface, LIGHT_BLUE, (r.left + 6, r.top + 5, r.width - 12, 15), 4, 2)
        draw_eyes(surface, r.centerx, r.top + 12, 8, 4)
        outlined_rect(surface, GRASS, (r.left + 4, r.top + 25, r.width - 8, r.height - 31), 6)

    def draw_bus(self, surface):
        r = self.rect
        for wheel_y in (r.top + 14, r.bottom - 32):
            pygame.draw.rect(surface, OUTLINE, (r.left - 4, wheel_y, 8, 18), border_radius=2)
            pygame.draw.rect(surface, OUTLINE, (r.right - 4, wheel_y, 8, 18), border_radius=2)
        outlined_rect(surface, RED, r, 9)
        outlined_rect(surface, LIGHT_BLUE, (r.left + 6, r.top + 6, r.width - 12, 24), 5, 2)
        draw_eyes(surface, r.centerx, r.top + 18, 12, 6)
        outlined_rect(surface, PINK, (r.left + 6, r.top + 36, r.width - 12, r.height - 62), 4, 2)
        for y in (r.top + 48, r.top + 72):
            outlined_rect(surface, CREAM, (r.centerx - 9, y, 18, 14), 3, 2)
        outlined_rect(surface, YELLOW, (r.left + 6, r.bottom - 22, r.width - 12, 10), 3, 2)

    def draw_scooter(self, surface):
        r = self.rect
        for wheel_y in (r.top, r.bottom - 13):
            pygame.draw.rect(surface, OUTLINE, (r.centerx - 3, wheel_y, 6, 13), border_radius=2)
        outlined_rect(surface, TEAL, (r.left + 4, r.top + 11, r.width - 8, 28), 6, 2)
        pygame.draw.line(surface, OUTLINE, (r.left - 1, r.top + 14), (r.right, r.top + 14), 4)
        outlined_ellipse(surface, PINK, (r.centerx - 10, r.centery - 6, 20, 15), 2)
        outlined_circle(surface, ORANGE, (r.centerx, r.centery - 1), 7, 2)


class Cow:
    WIDTH = 70
    HEIGHT = 34
    WALK_SPEED = 80

    def __init__(self, direction):
        self.direction = direction
        self.x = 20 if direction > 0 else WIDTH - 20
        self.y = SPAWN_Y

    @property
    def rect(self):
        return centred_rect(self.WIDTH, self.HEIGHT, self.x, self.y)

    @property
    def hitbox(self):
        return self.rect.inflate(-6, -4)

    def update(self, dt, speed):
        self.y += speed * dt
        self.x += self.direction * self.WALK_SPEED * dt

    def is_gone(self):
        return self.y - self.HEIGHT > HEIGHT or self.x < -60 or self.x > WIDTH + 60

    def draw(self, surface):
        r = self.rect
        d = self.direction
        cy = r.centery
        if d > 0:
            body = pygame.Rect(r.left, r.top, 54, r.height)
            head = pygame.Rect(r.right - 22, cy - 11, 22, 22)
            nose = pygame.Rect(head.right - 9, cy - 6, 9, 12)
        else:
            body = pygame.Rect(r.right - 54, r.top, 54, r.height)
            head = pygame.Rect(r.left, cy - 11, 22, 22)
            nose = pygame.Rect(head.left, cy - 6, 9, 12)
        tail_x = body.left if d > 0 else body.right
        pygame.draw.line(surface, OUTLINE, (tail_x, cy), (tail_x - 9 * d, cy + 7), 3)
        pygame.draw.circle(surface, OUTLINE, (tail_x - 9 * d, cy + 8), 3)
        outlined_rect(surface, WHITE, body, 12)
        pygame.draw.ellipse(surface, OUTLINE, (body.left + 10, body.top + 5, 16, 11))
        pygame.draw.ellipse(surface, OUTLINE, (body.left + 30, body.top + 17, 12, 9))
        for side in (-1, 1):
            horn_start = (head.centerx, cy + side * 9)
            horn_end = (head.centerx + d * 5, cy + side * 15)
            pygame.draw.line(surface, OUTLINE, horn_start, horn_end, 5)
            pygame.draw.line(surface, CREAM, horn_start, horn_end, 2)
        outlined_rect(surface, WHITE, head, 7)
        pygame.draw.rect(surface, PINK, nose, border_radius=4)
        for side in (-1, 1):
            pygame.draw.circle(surface, OUTLINE, (head.centerx - d * 3, cy + side * 6), 2)


def next_safe_lane(previous, rng=random):
    options = [lane for lane in (previous - 1, previous, previous + 1)
               if 0 <= lane < LANE_COUNT]
    return rng.choice(options)


def make_wave(safe_lane, rng=random, fill_chance=0.75):
    wave = []
    for lane in range(LANE_COUNT):
        if lane != safe_lane and rng.random() < fill_chance:
            kind = rng.choices(KINDS, weights=KIND_WEIGHTS)[0]
            wave.append(Vehicle(kind, lane, SPAWN_Y))
    return wave


def find_vehicle_ahead(vehicles, lane, van_y, reach=320):
    best = None
    for v in vehicles:
        if v.lane != lane or v.y < 0 or v.y >= van_y or van_y - v.y > reach:
            continue
        if best is None or v.y > best.y:
            best = v
    return best


def can_move_to(vehicle, lane, vehicles, cow=None):
    if not 0 <= lane < LANE_COUNT:
        return False
    wanted = vehicle.rect_at(lane).inflate(0, 20)
    for other in vehicles:
        if other is not vehicle and wanted.colliderect(other.rect_at(other.lane)):
            return False
    return not (cow and wanted.colliderect(cow.rect.inflate(10, 10)))


def horn_move(vehicle, vehicles, cow=None, rng=random):
    sides = [-1, 1]
    rng.shuffle(sides)
    for side in sides:
        lane = vehicle.lane + side
        if can_move_to(vehicle, lane, vehicles, cow):
            vehicle.lane = lane
            return True
    return False
