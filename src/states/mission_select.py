"""关卡选择界面 — 图形化任务卡片."""

import pygame
import json
import os
from config import *
from missions.data import MISSIONS
from states.briefing import BriefingState


class MissionSelectState:
    """Grid of mission cards with brief descriptions."""

    def __init__(self, game):
        self.game = game
        self.body_font = game.fonts[14]
        self.small_font = game.fonts[12]
        self.title_font = game.fonts[20]

        # Load save data for unlocked missions
        self.last_unlocked = 0
        save_path = os.path.join(os.path.dirname(__file__), '..', 'save.json')
        try:
            with open(save_path) as f:
                data = json.load(f)
                self.last_unlocked = data.get("last_mission", 0)
        except Exception:
            pass

        self.cards = []
        self._build_cards()

        # Grid layout: 4 columns x 2 rows
        self.cols = 4
        self.card_w = 270
        self.card_h = 250
        self.gap_x = 30
        self.gap_y = 25
        total_w = self.cols * self.card_w + (self.cols - 1) * self.gap_x
        self.grid_x = (SCREEN_WIDTH - total_w) // 2
        self.grid_y = 120

        self.hover_idx = -1

    def _build_cards(self):
        """Build mission card data."""
        self.cards = []
        for i, m in enumerate(MISSIONS):
            locked = i > self.last_unlocked + 1 and i > 0
            completed = i <= self.last_unlocked and i > 0
            desc = m.get('briefing', '').replace('\n', ' ')[:80]
            if len(desc) >= 80:
                desc = desc[:77] + '...'
            targets_str = ", ".join(t['name'] for t in m.get('targets', []))
            self.cards.append({
                "index": i,
                "title": m['title'],
                "location": m.get('location', ''),
                "desc": desc,
                "targets": targets_str,
                "objectives": m.get('objectives', []),
                "locked": locked,
                "completed": completed,
            })

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.game.pop_state()
            elif event.key == pygame.K_RETURN and self.hover_idx >= 0:
                self._enter_mission(self.hover_idx)
        elif event.type == pygame.MOUSEMOTION:
            self.hover_idx = self._hit_test(event.pos[0], event.pos[1])
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.hover_idx >= 0:
                self._enter_mission(self.hover_idx)

    def _hit_test(self, mx, my):
        for i, card in enumerate(self.cards):
            col = i % self.cols
            row = i // self.cols
            cx = self.grid_x + col * (self.card_w + self.gap_x)
            cy = self.grid_y + row * (self.card_h + self.gap_y)
            if cx <= mx <= cx + self.card_w and cy <= my <= cy + self.card_h:
                return i
        return -1

    def _enter_mission(self, idx):
        if idx < 0 or idx >= len(self.cards):
            return
        if self.cards[idx]["locked"]:
            return
        self.game.push_state(BriefingState(self.game, idx))

    def update(self, dt):
        pass

    def draw(self):
        screen = self.game.screen
        screen.fill(BLACK)

        title = self.title_font.render("选 择 任 务", True, GREEN_BRIGHT)
        tr = title.get_rect(center=(SCREEN_WIDTH // 2, 50))
        screen.blit(title, tr)

        hint = self.small_font.render("Esc 返回  鼠标点击选择", True, GREEN_DARK)
        hr = hint.get_rect(center=(SCREEN_WIDTH // 2, 80))
        screen.blit(hint, hr)

        for i, card in enumerate(self.cards):
            col = i % self.cols
            row = i // self.cols
            cx = self.grid_x + col * (self.card_w + self.gap_x)
            cy = self.grid_y + row * (self.card_h + self.gap_y)
            is_hover = (i == self.hover_idx)
            self._draw_card(screen, card, cx, cy, is_hover)

    def _draw_card(self, screen, card, x, y, hover):
        w, h = self.card_w, self.card_h

        if card["locked"]:
            bg = (3, 10, 3)
            border = GREEN_DARK
            text_c = GREEN_DARK
        elif hover:
            bg = (5, 20, 5)
            border = GREEN_BRIGHT
            text_c = GREEN_BRIGHT
        elif card["completed"]:
            bg = (3, 10, 3)
            border = GREEN_DIM
            text_c = GREEN_DIM
        else:
            bg = (3, 8, 3)
            border = GREEN
            text_c = GREEN

        pygame.draw.rect(screen, bg, (x, y, w, h))
        pygame.draw.rect(screen, border, (x, y, w, h), 2)

        # Number badge
        status_str = ""
        if card["locked"]:
            status_str = " LOCKED"
        elif card["completed"]:
            status_str = " COMPLETED"
        num = self.body_font.render(f"#{card['index'] + 1}{status_str}", True, text_c)
        screen.blit(num, (x + 10, y + 8))

        # Title
        title = self.body_font.render(card['title'], True, text_c)
        screen.blit(title, (x + 10, y + 32))

        # Location
        loc = self.small_font.render(card['location'], True, GREEN_DIM)
        screen.blit(loc, (x + 10, y + 54))

        # Separator
        pygame.draw.line(screen, GREEN_DARK, (x + 10, y + 72), (x + w - 10, y + 72), 1)

        # Objectives
        oy = y + 80
        for obj in card['objectives']:
            short = obj if len(obj) <= 20 else obj[:18] + ".."
            r = self.small_font.render(f"  {short}", True, GREEN_DIM)
            screen.blit(r, (x + 8, oy))
            oy += 17

        # Targets
        if card['targets']:
            tgt = self.small_font.render(f"  {card['targets']}", True, GREEN_DARK)
            screen.blit(tgt, (x + 8, oy + 5))

        # Phase indicator
        idx = card['index']
        if idx >= 6:
            tag = "Counter-battery"
        elif idx >= 3:
            tag = "Moving targets"
        else:
            tag = "Static targets"
        tr = self.small_font.render(tag, True, GREEN_DARK)
        screen.blit(tr, (x + 10, y + h - 22))

        # Desc
        dr = self.small_font.render(card['desc'], True, GREEN_DARK)
        screen.blit(dr, (x + 10, y + h - 42))
