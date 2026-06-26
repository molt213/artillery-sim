"""射表查看器 — Scrollable + draggable CRT-style firing table display."""

import pygame
from config import *
from tools.firing_table import FiringTable


class FiringTableViewer:
    """Displays the firing table. Draggable by the title bar, scrollable."""

    def __init__(self, game):
        self.game = game
        self.ft = FiringTable()
        self.visible = False
        self.scroll_y = 0
        self.max_scroll = 0
        self.x = 0
        self.y = 0
        self.width = 560
        self.height = 500
        self.lines = []
        self.dragging = False
        self.drag_off_x = 0
        self.drag_off_y = 0

    def toggle(self):
        self.visible = not self.visible
        if self.visible:
            self.scroll_y = 0
            self.lines = self.ft.get_table_lines()
            self.dragging = False

    def handle_event(self, event):
        if not self.visible:
            return

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 4:  # Scroll up
                self.scroll_y = max(0, self.scroll_y - 3)
            elif event.button == 5:  # Scroll down
                self.scroll_y = min(self.max_scroll, self.scroll_y + 3)
            elif event.button == 1:
                mx, my = event.pos
                if (self.x <= mx <= self.x + self.width and
                        self.y <= my <= self.y + 30):
                    self.dragging = True
                    self.drag_off_x = mx - self.x
                    self.drag_off_y = my - self.y

        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                self.dragging = False

        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                self.x = event.pos[0] - self.drag_off_x
                self.y = event.pos[1] - self.drag_off_y

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.visible = False
            elif event.key == pygame.K_UP:
                self.scroll_y = max(0, self.scroll_y - 1)
            elif event.key == pygame.K_DOWN:
                self.scroll_y = min(self.max_scroll, self.scroll_y + 1)
            elif event.key == pygame.K_PAGEUP:
                self.scroll_y = max(0, self.scroll_y - 20)
            elif event.key == pygame.K_PAGEDOWN:
                self.scroll_y = min(self.max_scroll, self.scroll_y + 20)

    def update(self):
        line_h = 18
        visible_lines = self.height // line_h - 3
        self.max_scroll = max(0, len(self.lines) - visible_lines)
        self.scroll_y = max(0, min(self.scroll_y, self.max_scroll))

    def draw(self, screen):
        if not self.visible:
            return

        bx, by = self.x, self.y
        w, h = self.width, self.height
        line_h = 18

        # Background
        pygame.draw.rect(screen, BLACK, (bx, by, w, h))
        pygame.draw.rect(screen, GREEN_DIM, (bx, by, w, h), 2)

        y_offset = by + 8

        for i in range(self.scroll_y, len(self.lines)):
            if y_offset > by + h - 8:
                break

            line_type, text = self.lines[i]
            if y_offset < by - line_h:
                y_offset += line_h
                continue

            if line_type == "header":
                rend = self.game.fonts[16].render(text, True, GREEN_BRIGHT)
                screen.blit(rend, (bx + 15, y_offset))
            elif line_type == "charge_hdr":
                rend = self.game.fonts[14].render(text, True, GREEN)
                screen.blit(rend, (bx + 10, y_offset))
            elif line_type == "col_hdr":
                rend = self.game.fonts[12].render(text, True, GREEN)
                screen.blit(rend, (bx + 10, y_offset))
            elif line_type == "data":
                rend = self.game.fonts[12].render(text, True, GREEN_DIM)
                screen.blit(rend, (bx + 10, y_offset))
            elif line_type == "note":
                rend = self.game.fonts[12].render(text, True, GREEN_DARK)
                screen.blit(rend, (bx + 10, y_offset))
            elif line_type == "divider":
                pygame.draw.line(screen, GREEN_DARK,
                                 (bx + 10, y_offset), (bx + w - 10, y_offset), 1)

            y_offset += line_h

        # Draggable title bar indicator
        title_bar_rect = pygame.Rect(bx, by, w, 30)
        pygame.draw.rect(screen, GREEN_DARK, title_bar_rect, 1)
        drag_hint = self.game.fonts[12].render("拖拽移动", True, GREEN_DARK)
        screen.blit(drag_hint, (bx + w - 70, by + 6))

        # Scroll indicator
        if self.max_scroll > 0:
            progress = self.scroll_y / self.max_scroll
            ind_y = by + 30 + int(progress * (h - 40))
            pygame.draw.rect(screen, GREEN, (bx + w - 6, ind_y, 4, 20), 1)
