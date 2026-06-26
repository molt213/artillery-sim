"""计算尺 — Slide rule for elevation correction calculations."""

import pygame
from config import *


class SlideRule:
    """Virtual slide rule — adjusts elevation based on target height difference."""

    def __init__(self, game):
        self.game = game
        self.x = 0
        self.y = 0
        self.width = 320
        self.slider_offset = 0.0  # -100 to +100 mm
        self.slider_height_diff = 0.0  # in meters
        self.dragging = False
        self.visible = False

        self.input_range = 10000  # default range in meters
        self.base_elevation = 45.0  # base elevation in degrees
        self.corrected_elevation = 45.0

    def toggle(self):
        self.visible = not self.visible

    def set_params(self, range_m, base_elevation_deg):
        """Set the base firing parameters for correction."""
        self.input_range = range_m
        self.base_elevation = base_elevation_deg
        self._update_correction()

    def _update_correction(self):
        """Calculate corrected elevation based on slide position."""
        # Convert slider offset to height difference (-200 to +200 meters)
        self.slider_height_diff = self.slider_offset * 2.0

        # Simple correction: for every 100m height diff, adjust elevation by ~1.5°
        correction = self.slider_height_diff / 100 * 1.5
        self.corrected_elevation = max(5, min(85, self.base_elevation - correction))

    def handle_event(self, event):
        if not self.visible:
            return

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mx, my = event.pos
                if (self.x <= mx <= self.x + self.width and
                        self.y + 30 <= my <= self.y + 90):
                    self.dragging = True
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                self.dragging = False
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                mx = event.pos[0]
                # Map mouse x to slider offset
                rel_x = mx - (self.x + 30)
                max_x = self.width - 60
                self.slider_offset = (rel_x / max_x) * 200 - 100
                self.slider_offset = max(-100, min(100, self.slider_offset))
                self._update_correction()
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.visible = False

    def draw(self, screen):
        if not self.visible:
            return

        bx, by = self.x, self.y

        # Background
        pygame.draw.rect(screen, BLACK, (bx - 5, by - 5, self.width + 10, 140))
        pygame.draw.rect(screen, GREEN_DIM, (bx - 5, by - 5, self.width + 10, 140), 1)

        # Title
        title = self.game.fonts[14].render("射击计算尺 — 高低差修正", True, GREEN_BRIGHT)
        screen.blit(title, (bx + 10, by + 5))

        # Fixed scale (top)
        for i in range(21):
            x = bx + 30 + int(i * (self.width - 60) / 20)
            h = 10 if i % 5 == 0 else 5
            pygame.draw.line(screen, GREEN, (x, by + 30), (x, by + 30 + h), 1)

        # Label
        zero_label = self.game.fonts[12].render("-200m", True, GREEN_DIM)
        screen.blit(zero_label, (bx + 10, by + 45))
        mid_label = self.game.fonts[12].render("0", True, GREEN_DIM)
        screen.blit(mid_label, (bx + self.width // 2 - 5, by + 45))
        max_label = self.game.fonts[12].render("+200m", True, GREEN_DIM)
        screen.blit(max_label, (bx + self.width - 45, by + 45))

        # Slider
        slider_x = bx + 30 + int((self.slider_offset + 100) / 200 * (self.width - 60))
        pygame.draw.rect(screen, GREEN, (slider_x - 15, by + 30, 30, 30), 2)
        pygame.draw.polygon(screen, GREEN_BRIGHT, [
            (slider_x, by + 30),
            (slider_x - 5, by + 20),
            (slider_x + 5, by + 20),
        ], 1)

        # Readout
        readout_y = by + 80
        diff_text = f"高低差: {self.slider_height_diff:+.0f}m"
        base_text = f"基准高低角: {self.base_elevation:.1f}°"
        corrected_text = f"修正高低角: {self.corrected_elevation:.1f}°"

        rend = self.game.fonts[14].render(diff_text, True, GREEN)
        screen.blit(rend, (bx + 10, readout_y))
        rend = self.game.fonts[14].render(base_text, True, GREEN_DIM)
        screen.blit(rend, (bx + 10, readout_y + 20))
        rend = self.game.fonts[14].render(corrected_text, True, GREEN_BRIGHT)
        screen.blit(rend, (bx + 10, readout_y + 40))

        inst = self.game.fonts[12].render("拖拽滑块修正 | Esc 关闭", True, GREEN_DARK)
        screen.blit(inst, (bx + 10, readout_y + 62))
