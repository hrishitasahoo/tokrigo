from pathlib import Path

import pygame

from game import FPS, Game
from vehicles import HEIGHT, WIDTH

DB_PATH = Path(__file__).with_name("tokrigo.db")


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("TokriGo")
    clock = pygame.time.Clock()
    game = Game(screen, DB_PATH)

    while not game.quit_requested:

        dt = min(clock.tick(FPS) / 1000, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                game.quit_requested = True
            else:
                game.handle_event(event)
        game.update(dt)
        game.draw()
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
