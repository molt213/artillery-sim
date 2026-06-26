"""火控计算机 ZD-1 — Automatic fire solution calculator."""

import pygame
import math
from config import (
    GREEN_BRIGHT, GREEN, GREEN_DIM, GREEN_DARK, BLACK,
    MUZZLE_VELOCITY_BASE, CHARGE_SPEED_MULTIPLIERS, GRAVITY,
)


class FireControlComputer:
    """Digital fire control computer — auto-calculates firing solutions."""

    def __init__(self, game):
        self.game = game
        self.x = 0
        self.y = 0
        self.visible = False

        # Input
        self.target_x = 0.0
        self.target_y = 0.0
        self.target_height = 0.0
        self.howitzer_x = 0.0
        self.howitzer_y = 0.0
        self.howitzer_height = 0.0

        # Input editing
        self.selected_field = 0  # 0-2: target x, target y, target height
        self.input_buffers = ["0", "0", "0"]
        self.editing = False

        # Output
        self.azimuth = 0.0
        self.elevation = 0.0
        self.range_m = 0.0
        self.flight_time = 0.0
        self.recommended_charge = 3

    def toggle(self):
        self.visible = not self.visible
        if self.visible:
            # Get current howitzer position from game state
            gs = self._get_gameplay()
            if gs:
                self.howitzer_x = gs.howitzer_x
                self.howitzer_y = gs.howitzer_y
                self.howitzer_height = 0  # flat terrain
                # Pre-fill from last plotting board marker if available
                if hasattr(gs, 'plotting_board') and gs.plotting_board:
                    marker = gs.plotting_board.get_last_marker()
                    if marker:
                        self.target_x = marker[0]
                        self.target_y = marker[1]
                        self.input_buffers = [
                            f"{self.target_x:.0f}",
                            f"{self.target_y:.0f}",
                            "0"
                        ]

    def _get_gameplay(self):
        if not self.game.states:
            return None
        top = self.game.states[-1]
        if hasattr(top, 'map_renderer'):
            return top
        return None

    def handle_event(self, event):
        if not self.visible:
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.visible = False
                return

            if event.key == pygame.K_TAB:
                # Switch field
                self.selected_field = (self.selected_field + 1) % 3
                self.editing = True
                return

            if event.key == pygame.K_RETURN:
                if self.editing:
                    self.editing = False
                    self._parse_inputs()
                    self._calculate()
                else:
                    # Auto-load to gun
                    self._auto_load()
                return

            if event.key == pygame.K_BACKSPACE:
                if self.editing:
                    self.input_buffers[self.selected_field] = \
                        self.input_buffers[self.selected_field][:-1]
                return

            if event.unicode.isdigit() or event.unicode in ('-', '.'):
                if self.editing:
                    self.input_buffers[self.selected_field] += event.unicode

    def _parse_inputs(self):
        try:
            self.target_x = float(self.input_buffers[0])
            self.target_y = float(self.input_buffers[1])
            self.target_height = float(self.input_buffers[2])
        except ValueError:
            pass

    def _calculate(self):
        """Compute firing solution."""
        dx = self.target_x - self.howitzer_x
        dy = self.target_y - self.howitzer_y
        self.range_m = math.hypot(dx, dy)

        if self.range_m < 10:
            return

        # Azimuth (0° = north, clockwise)
        self.azimuth = (math.degrees(math.atan2(dx, -dy)) + 360) % 360

        # Determine best charge based on range
        for charge_num in range(5, 0, -1):
            v0 = MUZZLE_VELOCITY_BASE * CHARGE_SPEED_MULTIPLIERS[charge_num]
            max_range = v0 * v0 / GRAVITY  # max range at 45 degrees
            if self.range_m <= max_range * 0.95:
                self.recommended_charge = charge_num
                break
        self.recommended_charge = max(1, min(5, self.recommended_charge))

        # Calculate elevation for the chosen charge
        v0 = MUZZLE_VELOCITY_BASE * CHARGE_SPEED_MULTIPLIERS[self.recommended_charge]
        # Range = v² * sin(2θ) / g  =>  θ = 0.5 * arcsin(range * g / v²)
        sin_2theta = self.range_m * GRAVITY / (v0 * v0)
        sin_2theta = max(-1, min(1, sin_2theta))
        self.elevation = math.degrees(0.5 * math.asin(sin_2theta))

        # Flat terrain — no height correction needed
        self.elevation = max(5, min(85, self.elevation))

        # Flight time (rough estimate)
        v0 = MUZZLE_VELOCITY_BASE * CHARGE_SPEED_MULTIPLIERS[self.recommended_charge]
        elev_rad = math.radians(self.elevation)
        self.flight_time = self.range_m / (v0 * math.cos(elev_rad))

    def _auto_load(self):
        """Load calculated solution into the gun's firing controls."""
        gs = self._get_gameplay()
        if gs and hasattr(gs, 'panel'):
            gs.panel.azimuth = self.azimuth
            gs.panel.elevation = self.elevation
            gs.panel.charge = self.recommended_charge
            self.visible = False

    def draw(self, screen):
        if not self.visible:
            return

        bx, by = self.x, self.y
        w, h = 360, 340

        # Background panel
        pygame.draw.rect(screen, BLACK, (bx, by, w, h))
        pygame.draw.rect(screen, GREEN_DIM, (bx, by, w, h), 2)

        # Title
        title = self.game.fonts[16].render("火控计算机 ZD-1", True, GREEN_BRIGHT)
        screen.blit(title, (bx + 10, by + 10))

        # Input fields
        labels = ["目标 X (m):", "目标 Y (m):", "目标高程 (m):"]
        for i, label in enumerate(labels):
            ly = by + 50 + i * 30
            rend = self.game.fonts[14].render(label, True, GREEN_DIM)
            screen.blit(rend, (bx + 15, ly))

            # Input box
            box_x = bx + 150
            box_color = GREEN_BRIGHT if (self.selected_field == i and self.editing) else GREEN_DARK
            pygame.draw.rect(screen, box_color, (box_x, ly, 150, 22), 1)

            buf = self.input_buffers[i]
            if self.selected_field == i and self.editing:
                buf += "▌"
            rend = self.game.fonts[14].render(buf, True, GREEN)
            screen.blit(rend, (box_x + 4, ly + 2))

            if i == 0 and self.selected_field == 0:
                # Show howitzer position for reference
                ref = self.game.fonts[12].render(
                    f"  (我方: {self.howitzer_x:.0f}, {self.howitzer_y:.0f})",
                    True, GREEN_DARK)
                screen.blit(ref, (box_x + 155, ly + 3))

        # Calculate button hint
        calc_hint = self.game.fonts[12].render(
            "Tab:切换字段  Enter:计算/装定", True, GREEN_DARK)
        screen.blit(calc_hint, (bx + 10, by + 140))

        # Separator
        pygame.draw.line(screen, GREEN_DARK, (bx + 10, by + 160), (bx + w - 10, by + 160), 1)

        # Results
        if self.range_m > 0:
            res_y = by + 175
            results = [
                f"目标距离: {self.range_m:.0f} m",
                f"方位角: {self.azimuth:.1f}°",
                f"高低角: {self.elevation:.1f}°",
                f"推荐发射药: {self.recommended_charge}号",
                f"预估飞行时间: {self.flight_time:.1f}s",
            ]
            for j, line in enumerate(results):
                color = GREEN_BRIGHT if ":" in line and j >= 1 else GREEN
                rend = self.game.fonts[14].render(line, True, color)
                screen.blit(rend, (bx + 15, res_y + j * 25))

            # Auto-load button hint
            btn_hint = self.game.fonts[14].render(
                "按 Enter 一键装定到火炮", True, GREEN_BRIGHT)
            screen.blit(btn_hint, (bx + 40, res_y + 130))
        else:
            no_data = self.game.fonts[14].render(
                "等待输入目标坐标...", True, GREEN_DIM)
            screen.blit(no_data, (bx + 40, by + 200))

        # Close hint
        close_hint = self.game.fonts[12].render("Esc 关闭", True, GREEN_DARK)
        screen.blit(close_hint, (bx + w - 70, by + h - 22))
