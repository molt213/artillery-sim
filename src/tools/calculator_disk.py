"""射击计算盘 — Analog circular calculator for firing solutions."""

import pygame
import math
from config import *


class CalculatorDisk:
    """Virtual circular calculator disk — drag to compute elevation from range."""

    def __init__(self, game):
        self.game = game
        self.x = 0
        self.y = 0
        self.radius = 130
        self.rotation = 0.0  # degrees
        self.dragging = False
        self.visible = False

        # The disk maps: outer ring = range (0-20,000m), inner ring = elevation (0-90°)
        self.current_range = 0
        self.current_elevation = 0

    def toggle(self):
        self.visible = not self.visible

    def handle_event(self, event):
        if not self.visible:
            return

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mx, my = event.pos
                dx = mx - self.x
                dy = my - self.y
                if math.hypot(dx, dy) <= self.radius + 10:
                    self.dragging = True
            elif event.button == 4:
                self.rotation = (self.rotation + 5) % 360
                self._update_readings()
            elif event.button == 5:
                self.rotation = (self.rotation - 5) % 360
                self._update_readings()
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                self.dragging = False
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                mx, my = event.pos
                dx = mx - self.x
                dy = my - self.y
                angle = math.degrees(math.atan2(-dx, -dy))
                self.rotation = angle % 360
                self._update_readings()
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.visible = False

    def _update_readings(self):
        """Convert rotation to range and elevation readings."""
        # Map rotation 0-360 to range 0-20000
        self.current_range = (self.rotation / 360) * 20000
        # Elevation from inner scale (compressed for realism)
        self.current_elevation = math.degrees(math.atan(self.current_range / 15000))

    def draw(self, screen):
        if not self.visible:
            return

        cx, cy = self.x, self.y
        r = self.radius

        # Background
        pygame.draw.circle(screen, BLACK, (cx, cy), r + 15)
        pygame.draw.circle(screen, GREEN_DIM, (cx, cy), r + 15, 2)

        # Outer ring — range markings
        for i in range(72):  # every 5 degrees
            angle = math.radians(i * 5 + self.rotation)
            inner = r - 10
            outer = r - 3
            if i % 6 == 0:  # major mark
                inner = r - 18
                sx = cx + inner * math.sin(angle)
                sy = cy - inner * math.cos(angle)
                ex = cx + outer * math.sin(angle)
                ey = cy - outer * math.cos(angle)
                pygame.draw.line(screen, GREEN, (sx, sy), (ex, ey), 2)
                # Label
                val = int((i / 72) * 20000)
                lx = cx + (r - 26) * math.sin(angle)
                ly = cy - (r - 26) * math.cos(angle)
                label = self.game.fonts[12].render(f"{val}", True, GREEN_DIM)
                screen.blit(label, (lx - 10, ly - 6))
            else:
                sx = cx + inner * math.sin(angle)
                sy = cy - inner * math.cos(angle)
                ex = cx + outer * math.sin(angle)
                ey = cy - outer * math.cos(angle)
                pygame.draw.line(screen, GREEN_DARK, (sx, sy), (ex, ey), 1)

        # Inner ring — elevation markings
        for i in range(36):
            angle = math.radians(i * 10 + self.rotation * 0.5)
            inner = r - 40
            outer = r - 30
            if i % 3 == 0:
                inner = r - 48
                sx = cx + inner * math.sin(angle)
                sy = cy - inner * math.cos(angle)
                ex = cx + outer * math.sin(angle)
                ey = cy - outer * math.cos(angle)
                pygame.draw.line(screen, GREEN_DIM, (sx, sy), (ex, ey), 2)
                val = int((i / 36) * 90)
                lx = cx + (r - 56) * math.sin(angle)
                ly = cy - (r - 56) * math.cos(angle)
                label = self.game.fonts[12].render(f"{val}°", True, GREEN_DIM)
                screen.blit(label, (lx - 10, ly - 6))
            else:
                sx = cx + inner * math.sin(angle)
                sy = cy - inner * math.cos(angle)
                ex = cx + outer * math.sin(angle)
                ey = cy - outer * math.cos(angle)
                pygame.draw.line(screen, GREEN_VERY_DARK, (sx, sy), (ex, ey), 1)

        # Center hub
        pygame.draw.circle(screen, GREEN_DIM, (cx, cy), 8, 1)
        pygame.draw.circle(screen, GREEN, (cx, cy), 3)

        # Index mark (top)
        pygame.draw.line(screen, GREEN_BRIGHT, (cx - 15, cy - r - 8), (cx + 15, cy - r - 8), 2)

        # Readout
        readout_y = cy + r + 30
        range_text = f"距离: {self.current_range:.0f}m"
        elev_text = f"高低角: {self.current_elevation:.1f}°"

        rend = self.game.fonts[14].render(range_text, True, GREEN_BRIGHT)
        screen.blit(rend, (cx - 60, readout_y))
        rend = self.game.fonts[14].render(elev_text, True, GREEN_BRIGHT)
        screen.blit(rend, (cx - 60, readout_y + 20))

        # Instruction
        inst = self.game.fonts[12].render("拖拽旋转 | Esc 关闭", True, GREEN_DARK)
        screen.blit(inst, (cx - 60, readout_y + 45))

    def get_elevation_for_range(self, range_m):
        """Get calculated elevation for a given range."""
        if range_m <= 0:
            return 0
        return math.degrees(math.atan(range_m / 15000))
