"""Entry point for the artillery fire control simulator."""

import pygame
import sys
from config import SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE, BLACK
from game import Game


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    # Try to load a font that supports Chinese characters
    font_family = None
    # Chinese fonts preferred first for Windows
    chinese_fonts = [
        "Microsoft YaHei", "Microsoft YaHei UI",
        "SimHei", "SimSun", "DengXian",
        "Source Han Sans SC", "Noto Sans SC",
        "FangSong", "KaiTi",
    ]
    western_fonts = ["Consolas", "Courier New", "DejaVu Sans Mono", "monospace"]

    # Try Chinese fonts first, verify they can render Chinese
    test_char = '中'  # 中
    for name in chinese_fonts + western_fonts:
        try:
            f = pygame.font.SysFont(name, 14)
            # Verify the font can render Chinese by checking glyph size
            surf = f.render(test_char, True, (255, 255, 255))
            if surf.get_width() > 0 and surf.get_height() > 0:
                font_family = name
                break
        except Exception:
            continue

    if not font_family:
        # Ultimate fallback: try to find a TTF in Windows fonts directory
        import os
        import glob
        font_dir = "C:/Windows/Fonts"
        for ttf in glob.glob(f"{font_dir}/msyh*.ttf") + glob.glob(f"{font_dir}/simhei*.ttf"):
            font_family = ttf
            break
        if not font_family:
            font_family = "monospace"

    game = Game(screen, font_family)
    running = True

    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            game.handle_event(event)

        if not running:
            break

        game.update(dt)
        screen.fill(BLACK)
        game.draw()
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
