"""Main menu state — CRT terminal style."""

import pygame
import json
import os
import sys
from config import *
from states.briefing import BriefingState
from states.mission_select import MissionSelectState


class MenuState:
    def __init__(self, game):
        self.game = game
        self.title_font = game.fonts[32]
        self.sub_font = game.fonts[16]
        self.body_font = game.fonts[14]
        self.clock = 0.0
        self.cursor_visible = True
        self.cursor_timer = 0.0

        self.menu_items = [
            ("开始新的战役", self.start_campaign),
            ("选择关卡", self.open_mission_select),
            ("退出", self.quit_game),
        ]
        self.selected = 0

        # Try to load save data for continue option
        save_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), 'save.json')
        try:
            with open(save_path) as f:
                save_data = json.load(f)
                last_mission = save_data.get("last_mission", 0)
                if last_mission > 0:
                    self.menu_items.insert(0, (
                        f"继续战役 (第{last_mission + 1}关)",
                        lambda idx=last_mission: self._continue_campaign(idx)
                    ))
        except (FileNotFoundError, json.JSONDecodeError):
            pass

    def start_campaign(self):
        self.game.push_state(BriefingState(self.game, mission_index=0))

    def open_mission_select(self):
        self.game.push_state(MissionSelectState(self.game))

    def quit_game(self):
        pygame.event.post(pygame.event.Event(pygame.QUIT))

    def _continue_campaign(self, mission_index):
        self.game.push_state(BriefingState(self.game, mission_index=mission_index))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.selected = (self.selected - 1) % len(self.menu_items)
            elif event.key == pygame.K_DOWN:
                self.selected = (self.selected + 1) % len(self.menu_items)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                label, action = self.menu_items[self.selected]
                if action:
                    action()
            elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4,
                               pygame.K_5, pygame.K_6, pygame.K_7, pygame.K_8):
                idx = event.key - pygame.K_1
                self.game.push_state(BriefingState(self.game, mission_index=idx))

    def update(self, dt):
        self.clock += dt
        self.cursor_timer += dt
        if self.cursor_timer > 0.5:
            self.cursor_visible = not self.cursor_visible
            self.cursor_timer = 0.0

    def draw(self):
        screen = self.game.screen
        w, h = screen.get_size()
        mid_x = w // 2
        mid_y = h // 2

        title = self.title_font.render("炮兵火控模拟系统", True, GREEN_BRIGHT)
        tr = title.get_rect(center=(mid_x, mid_y - 180))
        screen.blit(title, tr)

        sub = self.sub_font.render("Artillery Fire Control Simulator", True, GREEN_DIM)
        sr = sub.get_rect(center=(mid_x, mid_y - 140))
        screen.blit(sub, sr)

        for i in range(60):
            x = mid_x - 250 + i * 8
            color = GREEN_DARK if i % 3 != 0 else GREEN_DIM
            screen.set_at((x, mid_y - 110), color)

        info_lines = [
            "赤峰山战役 · 1985",
            "",
            "你是指挥部的一名炮兵排长。",
            "边境告急，你的火炮是前线唯一的火力支援。",
            "利用观察哨数据，解算射击诸元，摧毁敌军目标。",
        ]
        y = mid_y - 80
        for line in info_lines:
            rendered = self.body_font.render(line, True, GREEN_DIM)
            r = rendered.get_rect(center=(mid_x, y))
            screen.blit(rendered, r)
            y += 22

        # Menu items
        y = mid_y + 30
        for i, (label, action) in enumerate(self.menu_items):
            color = GREEN_BRIGHT if i == self.selected else GREEN_DIM
            prefix = "▸ " if i == self.selected else "  "
            if action is None:
                color = GREEN_DARK
            text = self.body_font.render(f"{prefix}{label}", True, color)
            r = text.get_rect(center=(mid_x, y))
            screen.blit(text, r)
            y += 32

        footer = self.body_font.render(
            "↑↓ 选择  Enter 确认  1-8跳关  v1.0", True, GREEN_DARK
        )
        fr = footer.get_rect(center=(mid_x, h - 30))
        screen.blit(footer, fr)
