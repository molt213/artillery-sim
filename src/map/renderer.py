"""Map renderer — draws terrain, contours, grid, and entities."""

import pygame
import math
from config import *


class MapRenderer:
    """Draws the tactical map."""

    def __init__(self, game, terrain):
        self.game = game
        self.terrain = terrain
        self.surface = pygame.Surface((MAP_WIDTH, MAP_HEIGHT))
        self.cached_bg = None
        self.needs_redraw = True

    def world_to_screen(self, x_m, y_m):
        """Convert map meters to screen pixel coordinates within map area."""
        sx = MAP_LEFT + x_m * M_TO_PIXEL_X
        sy = MAP_TOP + y_m * M_TO_PIXEL_Y
        return sx, sy

    def screen_to_world(self, sx, sy):
        """Convert screen pixel to map meters."""
        x_m = (sx - MAP_LEFT) / M_TO_PIXEL_X
        y_m = (sy - MAP_TOP) / M_TO_PIXEL_Y
        return x_m, y_m

    def world_to_local(self, x_m, y_m):
        """Convert map meters to local surface coordinates."""
        lx = x_m * M_TO_PIXEL_X
        ly = y_m * M_TO_PIXEL_Y
        return lx, ly

    def rebuild_cache(self):
        """Redraw static map elements (grid only)."""
        surf = self.surface
        surf.fill(BLACK)
        self._draw_grid(surf)
        self._draw_grid_labels(surf)
        self.cached_bg = surf.copy()
        self.needs_redraw = False

    def _draw_grid(self, surf):
        """Draw coordinate grid squares."""
        for i in range(GRID_COLS + 1):
            x = int(i * GRID_SIZE_M * M_TO_PIXEL_X)
            pygame.draw.line(surf, GREEN_VERY_DARK, (x, 0), (x, MAP_HEIGHT), 1)
        for i in range(GRID_ROWS + 1):
            y = int(i * GRID_SIZE_M * M_TO_PIXEL_Y)
            pygame.draw.line(surf, GREEN_VERY_DARK, (0, y), (MAP_WIDTH, y), 1)

    def _draw_grid_labels(self, surf):
        """Draw grid coordinate labels."""
        font = self.game.fonts[12]
        for i in range(GRID_COLS):
            label = f"{chr(65 + i)}"  # A, B, C, ...
            x = int((i + 0.5) * GRID_SIZE_M * M_TO_PIXEL_X)
            rend = font.render(label, True, GREEN_DARK)
            r = rend.get_rect(center=(x, 12))
            surf.blit(rend, r)

        for i in range(GRID_ROWS):
            label = f"{i + 1}"  # 1, 2, 3, ...
            y = int((i + 0.5) * GRID_SIZE_M * M_TO_PIXEL_Y)
            rend = font.render(label, True, GREEN_DARK)
            r = rend.get_rect(center=(8, y))
            surf.blit(rend, r)

    def _draw_entities(self, surf):
        """Draw dynamic entities (player, observers, targets, shells)."""
        gs = self.game.states[-1] if self.game.states else None
        if not hasattr(gs, 'mission'):
            return

        mission = gs.mission
        # Draw observers
        for obs in mission.get('observers', []):
            lx, ly = self.world_to_local(obs['x_m'], obs['y_m'])
            # Draw observer triangle
            points = [
                (lx, ly - 6),
                (lx - 4, ly + 4),
                (lx + 4, ly + 4),
            ]
            pygame.draw.polygon(surf, GREEN_DIM, points, 1)
            # Label
            label = self.game.fonts[12].render(obs['name'], True, GREEN_DIM)
            surf.blit(label, (lx + 6, ly - 6))

        # Draw targets
        for target in gs.targets:
            if target.get('destroyed'):
                continue
            lx, ly = self.world_to_local(target['x_m'], target['y_m'])
            color = RED if target.get('armored') else GREEN
            if target.get('identified', False):
                # Crosshair for identified targets (mission 1 only)
                size = 6
                pygame.draw.line(surf, color, (lx - size, ly), (lx + size, ly), 1)
                pygame.draw.line(surf, color, (lx, ly - size), (lx, ly + size), 1)
                pygame.draw.circle(surf, color, (int(lx), int(ly)), size, 1)
                label = self.game.fonts[12].render(target['name'], True, color)
                surf.blit(label, (lx + 8, ly - 6))
            # else: targets hidden from mission 2+ — find via observer reports

        # Draw player howitzer position
        lx, ly = self.world_to_local(gs.howitzer_x, gs.howitzer_y)
        # Howitzer icon
        points = [
            (lx, ly - 8),
            (lx - 5, ly + 5),
            (lx + 5, ly + 5),
        ]
        pygame.draw.polygon(surf, GREEN_BRIGHT, points, 2)
        label = self.game.fonts[12].render("PL-66", True, GREEN_BRIGHT)
        surf.blit(label, (lx + 8, ly - 4))

        # Draw shell if in flight
        if gs.active_shell:
            sx, sy = gs.active_shell.get_screen_pos()
            # Shell trail
            if gs.shell_trail and len(gs.shell_trail) > 1:
                trail_points = [(int(p[0]), int(p[1])) for p in gs.shell_trail]
                if len(trail_points) > 1:
                    pygame.draw.lines(surf, GREEN_DIM, False, trail_points, 1)
            # Shell position
            pygame.draw.circle(surf, GREEN_BRIGHT, (int(sx), int(sy)), 3)

        # Draw impact marker
        if gs.impact_marker:
            ix, iy = gs.impact_marker
            pygame.draw.circle(surf, GREEN_BRIGHT, (int(ix), int(iy)), int(gs.impact_radius * M_TO_PIXEL_X), 1)
            # Cross at impact
            size = 8
            pygame.draw.line(surf, GREEN_BRIGHT, (ix - size, iy), (ix + size, iy), 1)
            pygame.draw.line(surf, GREEN_BRIGHT, (ix, iy - size), (ix, iy + size), 1)

        # Draw plotting board overlays
        if hasattr(gs, 'plotting_board') and gs.plotting_board:
            gs.plotting_board.draw_overlay(surf)

    def draw(self, screen):
        """Main draw call — renders entire map area including entities."""
        if self.needs_redraw or self.cached_bg is None:
            self.rebuild_cache()

        # Start from cached background
        surf = self.surface
        if self.cached_bg:
            surf.blit(self.cached_bg, (0, 0))

        # Draw dynamic entities on top
        self._draw_entities(surf)

        # Draw the map border
        border_rect = pygame.Rect(MAP_LEFT - 1, MAP_TOP - 1, MAP_WIDTH + 2, MAP_HEIGHT + 2)
        pygame.draw.rect(screen, GREEN_DIM, border_rect, 1)

        # Blit to screen
        screen.blit(surf, (MAP_LEFT, MAP_TOP))
