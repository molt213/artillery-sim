"""Mission briefing state — shows intel and objectives before the mission."""

import pygame
from config import *
from missions.data import MISSIONS
from states.gameplay import GameplayState


class BriefingState:
    def __init__(self, game, mission_index=0):
        self.game = game
        self.mission_index = mission_index
        self.mission = MISSIONS[mission_index]
        self.body_font = game.fonts[14]
        self.title_font = game.fonts[20]
        self.header_font = game.fonts[16]
        self.scroll_y = 0
        self.max_scroll = 0
        self.lines = self._build_lines()

    def _build_lines(self):
        m = self.mission
        lines = []
        lines.append(("header", f"绝密 · 任务简报 #{self.mission_index + 1}"))
        lines.append(("spacer", ""))
        lines.append(("title", f"{m['title']}"))
        lines.append(("normal", f"地点：{m['location']}"))
        lines.append(("normal", f"时间：{m['date']}"))
        lines.append(("spacer", ""))
        lines.append(("section", "— 敌情 —"))
        lines.append(("normal", m['enemy']))
        lines.append(("spacer", ""))
        lines.append(("section", "— 战况 —"))
        lines.append(("normal", m['background']))
        lines.append(("spacer", ""))
        lines.append(("section", "— 任务目标 —"))
        for i, obj in enumerate(m['objectives']):
            lines.append(("objective", f"  ☐ {i + 1}. {obj}"))
        lines.append(("spacer", ""))
        lines.append(("section", "— 火力支援 —"))
        lines.append(("normal",
            f"  HE 弹 × {m['support']['HE']}     "
            f"AP 弹 × {m['support']['AP']}     "
            f"发射药包 × {m['support']['charges']}"))
        lines.append(("spacer", ""))
        lines.append(("section", "— 任务简报 —"))
        for line in m['briefing'].split('\n'):
            lines.append(("normal", line))
        lines.append(("spacer", ""))
        lines.append(("action", "按 Enter 接受任务    按 Esc 返回主菜单"))
        return lines

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                self.game.push_state(GameplayState(self.game, self.mission_index))
            elif event.key == pygame.K_ESCAPE:
                self.game.pop_state()
            elif event.key == pygame.K_UP:
                self.scroll_y = max(0, self.scroll_y - 20)
            elif event.key == pygame.K_DOWN:
                self.scroll_y = min(self.max_scroll, self.scroll_y + 20)

    def update(self, dt):
        # Calculate max scroll based on line count
        line_height = 22
        visible_height = 600
        total_height = len(self.lines) * line_height
        self.max_scroll = max(0, total_height - visible_height)

    def draw(self):
        screen = self.game.screen
        w, h = screen.get_size()

        # Background
        screen.fill(BLACK)

        # Top bar
        top_rect = pygame.Rect(0, 0, w, TOP_BAR_HEIGHT)
        pygame.draw.rect(screen, GREEN_DARK, top_rect, 1)

        # Decorative header
        header_text = f"  炮兵火控模拟系统 v1.0  |  赤峰山战役  |  第{self.mission_index + 1}关"
        hdr = self.game.fonts[14].render(header_text, True, GREEN_DIM)
        screen.blit(hdr, (10, 8))

        # Draw scrollable briefing content
        line_height = 22
        y = 50 - self.scroll_y
        x_start = 60
        for line_type, text in self.lines:
            if y < -line_height or y > h + 10:
                y += line_height
                continue
            if line_type == "spacer":
                y += line_height // 2
                continue
            elif line_type == "header":
                rend = self.game.fonts[20].render(text, True, GREEN_BRIGHT)
            elif line_type == "title":
                rend = self.game.fonts[16].render(text, True, GREEN)
            elif line_type == "section":
                rend = self.game.fonts[16].render(text, True, GREEN_BRIGHT)
            elif line_type == "objective":
                rend = self.body_font.render(text, True, GREEN)
            elif line_type == "action":
                rend = self.body_font.render(text, True, GREEN_DIM)
            else:
                rend = self.body_font.render(text, True, GREEN_DIM)
            screen.blit(rend, (x_start, y))
            y += line_height

        # Scroll indicator
        if self.max_scroll > 0:
            progress = self.scroll_y / max(self.max_scroll, 1)
            bar_y = 50 + int(progress * (h - 100))
            screen.set_at((w - 15, bar_y), GREEN_BRIGHT)
            screen.set_at((w - 14, bar_y), GREEN_BRIGHT)
            screen.set_at((w - 15, bar_y + 1), GREEN_BRIGHT)
            screen.set_at((w - 14, bar_y + 1), GREEN_BRIGHT)
