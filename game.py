import random
import sqlite3

import pygame

import scores
from items import DRAWERS, ITEM_POINTS, Cargo, Item, random_item_kind
from vehicles import (BLUE, CREAM, GRASS, GRASS_DARK, GRAY, HEIGHT, LANE_COUNT, LANE_WIDTH,
                      ORANGE, OUTLINE, PINK, PURPLE, RED, ROAD, ROAD_LEFT, ROAD_RIGHT,
                      SIDEWALK, SKY, SPAWN_Y, TEAL, WHITE, WIDTH, YELLOW, Cow, Van,
                      find_vehicle_ahead, horn_move, make_wave, next_safe_lane,
                      outlined_circle, outlined_polygon, outlined_rect)

FPS = 60

START_SPEED = 150
MAX_SPEED = 340
SPEED_GROWTH = 2.5
WAVE_GAP = 220
MENU_SCROLL = 60

MAX_HEALTH = 100
CRASH_DAMAGE = 25
INVULNERABLE_TIME = 1.2

HORN_COOLDOWN = 3.0
CHAI_TIME = 5.0
CHAI_SLOWDOWN = 0.5
COW_CHANCE = 0.12
COW_START_TIME = 10

BLOCK = 70

SIDE_PATTERN = [("shop", RED), ("tree", None), ("shop", YELLOW), ("shop", BLUE),
                ("tree", None), ("shop", PINK), ("shop", TEAL), ("shop", PURPLE),
                ("tree", None), ("shop", ORANGE)]


INSTRUCTIONS = [
    ("arrows", "Press the LEFT and RIGHT arrow keys to change lanes."),
    ("veggies", "Drive into groceries to collect them. Veggies give 10 points, "
                "bread 15, milk 20 and eggs 30."),
    ("heart", "Do not hit vehicles or cows! A crash costs one heart and breaks some "
              "groceries. Broken groceries give no points. No hearts left means game over."),
    ("horn", "Press H to honk. The vehicle in front moves aside if there is space. "
             "Wait 3 seconds to honk again."),
    ("chai", "Chai cup: traffic slows down for 5 seconds."),
    ("bubble", "Bubble wrap: protects your groceries in the next crash."),
]


def wrap_text(font, text, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if font.size(trial)[0] <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    lines.append(line)
    return lines


def lighter(color):
    return tuple(min(255, c + 45) for c in color)


class Button:
    def __init__(self, label, rect, color, action):
        self.label = label
        self.rect = pygame.Rect(rect)
        self.color = color
        self.action = action


class Game:
    def __init__(self, screen, db_path="tokrigo.db", rng=None):
        pygame.font.init()
        self.screen = screen
        self.db_path = db_path
        self.rng = rng or random.Random()
        self.make_fonts()
        self.make_buttons()
        self.text_cache = {}
        self.quit_requested = False
        self.mouse_pos = (-1, -1)
        self.selected = 0
        self.state = "start"
        self.top = self.load_top()
        self.reset()

    def make_fonts(self):
        self.font_title = self.fitting_font("TokriGo", 290, 110)
        self.font_big = pygame.font.Font(None, 72)
        self.font_mid = pygame.font.Font(None, 44)
        self.font_button = pygame.font.Font(None, 38)
        self.font = pygame.font.Font(None, 28)
        self.font_small = pygame.font.Font(None, 24)
        self.font_help, self.help_rows = self.fitting_instructions()

    def fitting_font(self, text, max_width, start_size):
        for size in range(start_size, 20, -4):
            font = pygame.font.Font(None, size)
            if font.size(text)[0] <= max_width:
                return font
        return pygame.font.Font(None, 20)

    def fitting_instructions(self):
        for size in range(28, 17, -1):
            font = pygame.font.Font(None, size)
            rows, total = self.layout_instructions(font)
            if total <= 380:
                break
        return font, rows

    def layout_instructions(self, font):
        rows, total = [], 0
        for icon, words in INSTRUCTIONS:
            lines = wrap_text(font, words, 270)
            height = max(44, len(lines) * font.get_linesize() + 10)
            rows.append((icon, lines, height))
            total += height + 6
        return rows, total

    def make_buttons(self):
        self.buttons = {
            "start": [Button("Start Game", (75, 212, 250, 62), ORANGE, "play"),
                      Button("Instructions", (75, 290, 250, 62), TEAL, "instructions")],
            "instructions": [Button("Back", (120, 523, 160, 50), ORANGE, "menu")],
            "over": [Button("Play Again", (35, 478, 160, 50), ORANGE, "play"),
                     Button("Menu", (205, 478, 160, 50), TEAL, "menu")],
        }


    def reset(self):
        self.van = Van()
        self.vehicles = []
        self.items = []
        self.cow = None
        self.cargo = Cargo()
        self.health = MAX_HEALTH
        self.time = 0.0
        self.scroll = 0.0
        self.progress = WAVE_GAP - 100
        self.safe_lane = 1
        self.invulnerable = 0.0
        self.horn_cooldown = 0.0
        self.horn_flash = 0.0
        self.chai_time = 0.0
        self.bubble = False
        self.message = ""
        self.message_time = 0.0
        self.popups = []

    def set_state(self, state):
        self.state = state
        self.selected = 0
        if state == "start":
            self.reset()

    def start_run(self):
        self.reset()
        self.set_state("playing")

    def say(self, text):
        self.message = text
        self.message_time = 2.0

    @property
    def score(self):
        return self.cargo.score()


    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.mouse_hover(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.click(event.pos)
        elif event.type == pygame.KEYDOWN:
            self.handle_key(event.key)

    def handle_key(self, key):
        if key == pygame.K_ESCAPE:
            self.escape()
        elif self.state in ("start", "instructions", "over"):
            self.menu_key(key)
        elif key == pygame.K_r:
            self.start_run()
        elif key == pygame.K_p and self.state in ("playing", "paused"):
            self.state = "paused" if self.state == "playing" else "playing"
        elif self.state == "playing":
            self.handle_play_key(key)

    def escape(self):
        if self.state == "start":
            self.quit_requested = True
        elif self.state == "playing":
            self.state = "paused"
        else:
            self.set_state("start")

    def menu_key(self, key):
        buttons = self.buttons[self.state]
        if key == pygame.K_UP:
            self.selected = (self.selected - 1) % len(buttons)
        elif key == pygame.K_DOWN:
            self.selected = (self.selected + 1) % len(buttons)
        elif key in (pygame.K_SPACE, pygame.K_RETURN):
            self.do(buttons[self.selected].action)
        elif self.state == "over" and key == pygame.K_r:
            self.start_run()
        elif self.state == "over" and key == pygame.K_m:
            self.set_state("start")

    def mouse_hover(self, pos):
        self.mouse_pos = pos
        for number, button in enumerate(self.buttons.get(self.state, [])):
            if button.rect.collidepoint(pos):
                self.selected = number

    def click(self, pos):
        for button in self.buttons.get(self.state, []):
            if button.rect.collidepoint(pos):
                self.do(button.action)
                return

    def do(self, action):
        if action == "play":
            self.start_run()
        elif action == "instructions":
            self.set_state("instructions")
        elif action == "menu":
            self.set_state("start")

    def handle_play_key(self, key):
        if key == pygame.K_LEFT:
            self.van.move(-1)
        elif key == pygame.K_RIGHT:
            self.van.move(1)
        elif key == pygame.K_h:
            self.honk()

    def honk(self):
        if self.horn_cooldown > 0:
            return
        self.horn_cooldown = HORN_COOLDOWN
        self.horn_flash = 0.4
        ahead = find_vehicle_ahead(self.vehicles, self.van.lane, self.van.y)
        if ahead and horn_move(ahead, self.vehicles, self.cow, self.rng):
            self.say("Horn: the road ahead cleared")


    def current_speed(self):
        speed = min(MAX_SPEED, START_SPEED + SPEED_GROWTH * self.time)
        if self.chai_time > 0:
            speed *= CHAI_SLOWDOWN
        return speed

    def update(self, dt):
        if self.state in ("start", "instructions"):
            self.scroll += MENU_SCROLL * dt
            return
        if self.state != "playing":
            return
        self.time += dt
        self.tick_timers(dt)
        speed = self.current_speed()
        self.scroll += speed * dt
        self.move_things(dt, speed)
        self.spawn(dt, speed)
        self.pick_up_items()
        self.check_crashes()
        if self.health <= 0:
            self.finish_run()

    def tick_timers(self, dt):
        self.invulnerable = max(0.0, self.invulnerable - dt)
        self.horn_cooldown = max(0.0, self.horn_cooldown - dt)
        self.horn_flash = max(0.0, self.horn_flash - dt)
        self.chai_time = max(0.0, self.chai_time - dt)
        self.message_time = max(0.0, self.message_time - dt)
        for popup in self.popups:
            popup[2] -= 50 * dt
            popup[3] -= dt
        self.popups = [p for p in self.popups if p[3] > 0]

    def move_things(self, dt, speed):
        self.van.update(dt)
        for thing in self.vehicles + self.items:
            thing.update(dt, speed)
        self.vehicles = [v for v in self.vehicles if not v.is_off_screen()]
        self.items = [i for i in self.items if not i.is_off_screen()]
        if self.cow:
            self.cow.update(dt, speed)
            if self.cow.is_gone():
                self.cow = None


    def spawn(self, dt, speed):
        self.progress += speed * dt
        if self.progress >= WAVE_GAP:
            self.progress -= WAVE_GAP
            self.spawn_row()

    def spawn_row(self):
        if self.cow is None and self.time > COW_START_TIME and self.rng.random() < COW_CHANCE:
            self.cow = Cow(self.rng.choice([-1, 1]))
        else:
            self.safe_lane = next_safe_lane(self.safe_lane, self.rng)
            self.vehicles += make_wave(self.safe_lane, self.rng)
        lane = self.rng.randrange(LANE_COUNT)
        kind = random_item_kind(self.rng)
        self.items.append(Item(kind, lane, SPAWN_Y - WAVE_GAP // 2))


    def pick_up_items(self):
        hitbox = self.van.hitbox
        for item in list(self.items):
            if hitbox.colliderect(item.rect):
                self.items.remove(item)
                self.collect(item.kind, item.x, item.y)

    def collect(self, kind, x=None, y=None):
        x = self.van.x if x is None else x
        y = self.van.y if y is None else y
        if kind in ITEM_POINTS:
            self.cargo.add(kind)
            self.popups.append([f"+{ITEM_POINTS[kind]}", x, y - 20, 0.8])
        elif kind == "chai":
            self.chai_time = CHAI_TIME
            self.say("Chai break: traffic slows")
        else:
            self.bubble = True
            self.say("Bubble wrap on")

    def check_crashes(self):
        if self.invulnerable > 0:
            return
        hitbox = self.van.hitbox
        for vehicle in self.vehicles:
            if hitbox.colliderect(vehicle.hitbox):
                self.vehicles.remove(vehicle)
                self.crash()
                return
        if self.cow and hitbox.colliderect(self.cow.hitbox):
            self.crash()

    def crash(self):
        self.health -= CRASH_DAMAGE
        self.invulnerable = INVULNERABLE_TIME
        if self.bubble:
            self.bubble = False
            self.say("Crash! Bubble wrap saved the cargo")
            return
        broken = self.cargo.break_some(self.rng)
        self.say(f"Crash! {broken} item(s) broke" if broken else "Crash!")


    def finish_run(self):
        self.set_state("over")
        try:
            scores.save_score(self.db_path, self.score, self.cargo.collected(),
                              len(self.cargo.broken))
        except sqlite3.Error:
            pass
        self.top = self.load_top()

    def load_top(self):
        try:
            return scores.top_scores(self.db_path, 5)
        except sqlite3.Error:
            return []


    def text(self, font, string, color, x, y, anchor="midtop", outline=None, thickness=2):
        image = font.render(string, True, color)
        if outline:
            shadow = font.render(string, True, outline)
            self.screen.blit(shadow, shadow.get_rect(**{anchor: (x + 1, y + 1)}))
        self.screen.blit(image, image.get_rect(**{anchor: (x, y)}))

    def outlined_text(self, font, string, color, outline, thickness):
        key = (id(font), string, color, outline, thickness)
        if key not in self.text_cache:
            if len(self.text_cache) > 300:
                self.text_cache.clear()
            main = font.render(string, True, color)
            edge = font.render(string, True, outline)
            width, height = main.get_size()
            image = pygame.Surface((width + 2 * thickness, height + 2 * thickness),
                                   pygame.SRCALPHA)
            for dx in range(-thickness, thickness + 1):
                for dy in range(-thickness, thickness + 1):
                    if dx * dx + dy * dy <= thickness * thickness + 1:
                        image.blit(edge, (thickness + dx, thickness + dy))
            image.blit(main, (thickness, thickness))
            self.text_cache[key] = image
        return self.text_cache[key]

    def draw_button(self, button, active):
        pygame.draw.rect(self.screen, OUTLINE if active else CREAM, button.rect)
        pygame.draw.rect(self.screen, OUTLINE, button.rect, 2)
        self.text(self.font_button, button.label, CREAM if active else OUTLINE,
                  button.rect.centerx, button.rect.centery, anchor="center")

    def draw_buttons(self):
        for number, button in enumerate(self.buttons[self.state]):
            self.draw_button(button, number == self.selected)

    def draw_panel(self, rect):
        pygame.draw.rect(self.screen, CREAM, rect)
        pygame.draw.rect(self.screen, OUTLINE, rect, 2)

    def draw_cloud(self, x, y):
        for dx, dy, radius in ((0, 0, 13), (16, -7, 17), (34, 0, 13)):
            pygame.draw.circle(self.screen, WHITE, (x + dx, y + dy), radius)
        pygame.draw.rect(self.screen, WHITE, (x, y - 1, 34, 13))

    def draw_heart(self, x, y, filled):
        color = RED if filled else GRAY
        left, right = (x - 5, y), (x + 5, y)
        triangle = [(x - 11, y + 3), (x + 11, y + 3), (x, y + 15)]
        pygame.draw.circle(self.screen, OUTLINE, left, 8)
        pygame.draw.circle(self.screen, OUTLINE, right, 8)
        pygame.draw.polygon(self.screen, OUTLINE, [(x - 14, y + 3), (x + 14, y + 3), (x, y + 18)])
        pygame.draw.circle(self.screen, color, left, 6)
        pygame.draw.circle(self.screen, color, right, 6)
        pygame.draw.polygon(self.screen, color, triangle)


    def draw(self):
        if self.state == "start":
            self.draw_start()
        elif self.state == "instructions":
            self.draw_instructions()
        else:
            self.draw_world(actors=True)
            if self.state in ("playing", "paused"):
                self.draw_hud()
            if self.state == "paused":
                self.draw_pause()
            elif self.state == "over":
                self.draw_over()

    def draw_world(self, actors):
        screen = self.screen
        screen.fill(GRASS)
        self.draw_sides()
        pygame.draw.rect(screen, SIDEWALK, (ROAD_LEFT - 10, 0, 10, HEIGHT))
        pygame.draw.rect(screen, SIDEWALK, (ROAD_RIGHT, 0, 10, HEIGHT))
        pygame.draw.rect(screen, ROAD, (ROAD_LEFT, 0, ROAD_RIGHT - ROAD_LEFT, HEIGHT))
        pygame.draw.rect(screen, OUTLINE, (ROAD_LEFT - 3, 0, 3, HEIGHT))
        pygame.draw.rect(screen, OUTLINE, (ROAD_RIGHT, 0, 3, HEIGHT))
        pygame.draw.rect(screen, WHITE, (ROAD_LEFT + 5, 0, 4, HEIGHT))
        pygame.draw.rect(screen, WHITE, (ROAD_RIGHT - 9, 0, 4, HEIGHT))
        self.draw_lane_marks()
        if not actors:
            return
        for item in self.items:
            item.draw(screen)
        for vehicle in self.vehicles:
            vehicle.draw(screen)
        if self.cow:
            self.cow.draw(screen)
        blinking = self.invulnerable > 0 and int(self.invulnerable * 10) % 2 == 0
        if not blinking:
            self.van.draw(screen, self.bubble)
        if self.horn_flash > 0:
            self.text(self.font_mid, "PEEP!", YELLOW, int(self.van.x), self.van.y - 90,
                      outline=OUTLINE, thickness=3)
        for text, x, y, _ in self.popups:
            self.text(self.font, text, WHITE, int(x), int(y), outline=OUTLINE, thickness=2)

    def draw_sides(self):
        count = len(SIDE_PATTERN)
        offset = int(self.scroll % (BLOCK * count))
        for i in range(-count, HEIGHT // BLOCK + 2):
            y = i * BLOCK + offset
            self.draw_side_block(SIDE_PATTERN[i % count], 4, y, "left")
            self.draw_side_block(SIDE_PATTERN[(i + 4) % count], ROAD_RIGHT + 16, y, "right")

    def draw_side_block(self, block, x, y, side):
        kind, color = block
        if kind == "tree":
            pygame.draw.circle(self.screen, GRASS_DARK, (x + 17, y + BLOCK // 2), 16)
        else:
            pygame.draw.rect(self.screen, SIDEWALK, (x, y + 8, 32, BLOCK - 16))

    def draw_lane_marks(self):
        offset = int(self.scroll % 80)
        for lane in range(1, LANE_COUNT):
            x = ROAD_LEFT + lane * LANE_WIDTH - 3
            for i in range(-1, HEIGHT // 80 + 2):
                pygame.draw.rect(self.screen, WHITE, (x, i * 80 + offset, 6, 38),
                                 border_radius=2)


    def draw_hud(self):
        total_hearts = MAX_HEALTH // CRASH_DAMAGE
        full_hearts = -(-max(0, self.health) // CRASH_DAMAGE)
        for n in range(total_hearts):
            self.draw_heart(22 + n * 30, 16, n < full_hearts)
        self.text(self.font_big, str(self.score), WHITE, WIDTH // 2, 8,
                  outline=OUTLINE, thickness=4)
        self.text(self.font_small, f"Items {self.cargo.collected()}", WHITE, WIDTH - 10, 14,
                  anchor="topright", outline=OUTLINE)
        self.draw_status_badges()
        if self.message_time > 0:
            self.text(self.font, self.message, WHITE, WIDTH // 2, 66,
                      outline=OUTLINE, thickness=2)

    def draw_status_badges(self):
        ready = self.horn_cooldown <= 0
        label = "Horn: H" if ready else f"Horn {self.horn_cooldown:.1f}s"
        outlined_rect(self.screen, GRASS if ready else GRAY, (8, 556, 108, 32), 10, 3)
        self.text(self.font_small, label, WHITE, 62, 565, outline=OUTLINE)
        if self.chai_time > 0:
            DRAWERS["chai"](self.screen, 146, 572)
            self.text(self.font_small, f"{self.chai_time:.1f}s", WHITE, 166, 563,
                      anchor="topleft", outline=OUTLINE)
        if self.bubble:
            DRAWERS["bubble"](self.screen, 262, 572)
            self.text(self.font_small, "Safe", WHITE, 282, 563, anchor="topleft",
                      outline=OUTLINE)


    def draw_top_scores(self, panel_y):
        panel = pygame.Rect(40, panel_y, 320, 580 - panel_y)
        self.draw_panel(panel)
        self.text(self.font_mid, "Top 5", OUTLINE, WIDTH // 2, panel_y + 10,
                  outline=OUTLINE, thickness=3)
        if not self.top:
            self.text(self.font, "No scores yet", OUTLINE, WIDTH // 2, panel_y + 62)
        for number, (score, collected, broken) in enumerate(self.top, start=1):
            line = f"{number}.  {score} pts   {collected} items, {broken} broken"
            self.text(self.font_small, line, OUTLINE, WIDTH // 2, panel_y + 46 + number * 25 - 10)

    def draw_start(self):
        self.draw_world(actors=False)
        self.draw_panel(pygame.Rect(40, 50, 320, 110))
        self.text(self.font_title, "TokriGo", OUTLINE, WIDTH // 2, 105, anchor="center")
        self.draw_buttons()
        self.draw_top_scores(375)

    def draw_instructions(self):
        self.draw_world(actors=False)
        self.draw_panel(pygame.Rect(15, 15, 370, 570))
        self.text(self.font_big, "How to Play", OUTLINE, WIDTH // 2, 26, outline=OUTLINE, thickness=4)
        line_height = self.font_help.get_linesize()
        y = 92
        for icon, lines, height in self.help_rows:
            self.draw_help_icon(icon, 48, y + height // 2)
            for number, line in enumerate(lines):
                self.text(self.font_help, line, OUTLINE, 82, y + 5 + number * line_height,
                          anchor="topleft")
            y += height + 6
        self.text(self.font_small, "P = pause    R = restart    Esc = menu", OUTLINE,
                  WIDTH // 2, 495)
        self.draw_buttons()

    def draw_help_icon(self, icon, x, y):
        if icon == "arrows":
            outlined_polygon(self.screen, ORANGE, [(x - 20, y), (x - 6, y - 10), (x - 6, y + 10)], 2)
            outlined_polygon(self.screen, ORANGE, [(x + 20, y), (x + 6, y - 10), (x + 6, y + 10)], 2)
        elif icon == "heart":
            self.draw_heart(x, y - 8, True)
        elif icon == "horn":
            outlined_rect(self.screen, WHITE, (x - 15, y - 15, 30, 30), 7, 3)
            self.text(self.font_mid, "H", OUTLINE, x, y, anchor="center")
        else:
            DRAWERS[icon](self.screen, x, y)

    def draw_pause(self):
        self.draw_panel(pygame.Rect(60, 220, 280, 140))
        self.text(self.font_big, "PAUSED", OUTLINE, WIDTH // 2, 238, outline=OUTLINE, thickness=4)
        self.text(self.font, "P: resume    R: restart", OUTLINE, WIDTH // 2, 305)
        self.text(self.font_small, "Esc: menu", OUTLINE, WIDTH // 2, 332)

    def draw_over(self):
        self.draw_panel(pygame.Rect(25, 35, 350, 525))
        self.text(self.font_big, "Game Over", OUTLINE, WIDTH // 2, 48, outline=OUTLINE, thickness=4)
        rows = [("Items collected", self.cargo.collected()),
                ("Items broken", len(self.cargo.broken))]
        for number, (label, value) in enumerate(rows):
            y = 122 + number * 36
            self.text(self.font_mid, label, OUTLINE, 55, y, anchor="topleft")
            self.text(self.font_mid, str(value), OUTLINE, 345, y, anchor="topright")
        self.text(self.font_mid, "Score", OUTLINE, 55, 214, anchor="topleft")
        self.text(self.font_big, str(self.score), OUTLINE, 345, 200, anchor="topright",
                  outline=OUTLINE, thickness=3)
        self.text(self.font_mid, "Top 5", OUTLINE, WIDTH // 2, 272, outline=OUTLINE, thickness=3)
        if not self.top:
            self.text(self.font, "No scores yet", OUTLINE, WIDTH // 2, 330)
        for number, (score, collected, broken) in enumerate(self.top, start=1):
            line = f"{number}.  {score} pts   {collected} items, {broken} broken"
            self.text(self.font_small, line, OUTLINE, WIDTH // 2, 295 + number * 26)
        self.draw_buttons()
