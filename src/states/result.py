"""Mission result / debriefing screen."""

import pygame
from config import *
from missions.data import MISSIONS


class ResultState:
    def __init__(self, game, mission_index, success, stats):
        self.game = game
        self.mission_index = mission_index
        self.success = success
        self.stats = stats  # dict with shots_fired, hits, etc.
        self.title_font = game.fonts[32]
        self.body_font = game.fonts[14]

        if success and mission_index < len(MISSIONS) - 1:
            self.can_proceed = True
        else:
            self.can_proceed = False

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                if self.success and self.mission_index < len(MISSIONS) - 1:
                    # Next mission
                    self.game.pop_state()
                    self.game.pop_state()  # pop gameplay + this result
                    idx = self.mission_index + 1
                    from states.briefing import BriefingState
                    self.game.push_state(BriefingState(self.game, idx))
                elif not self.success:
                    # Retry — pop twice (result + gameplay) then push fresh
                    self.game.pop_state()
                    from states.gameplay import GameplayState
                    self.game.push_state(GameplayState(self.game, self.mission_index))
                return
            if event.key in (pygame.K_ESCAPE, pygame.K_SPACE):
                # Back to menu
                while self.game.states:
                    self.game.pop_state()
                from states.menu import MenuState
                self.game.push_state(MenuState(self.game))

    def update(self, dt):
        pass

    def draw(self):
        screen = self.game.screen
        w, h = screen.get_size()
        mid_x = w // 2

        screen.fill(BLACK)

        if self.success:
            title = self.title_font.render("任务成功", True, GREEN_BRIGHT)
            sub = self.body_font.render("目标准确摧毁。干得好，排长！", True, GREEN)
        else:
            title = self.title_font.render("任务失败", True, RED)
            sub = self.body_font.render("未能完成任务。重新审视战术，再试一次。", True, RED)

        tr = title.get_rect(center=(mid_x, h // 2 - 80))
        screen.blit(title, tr)
        sr = sub.get_rect(center=(mid_x, h // 2 - 40))
        screen.blit(sub, sr)

        # Stats
        y = h // 2
        for key, val in self.stats.items():
            labels = {"shots_fired": "发射次数", "hits": "命中次数", "accuracy": "命中率"}
            label = labels.get(key, key)
            text = self.body_font.render(f"  {label}: {val}", True, GREEN_DIM)
            tr = text.get_rect(center=(mid_x, y))
            screen.blit(text, tr)
            y += 24

        # Next action
        y = h // 2 + 80
        if self.can_proceed:
            text = self.body_font.render("按 Enter 继续下一关", True, GREEN)
        elif self.success:
            text = self.body_font.render(
                "全部关卡完成！按 Esc 返回主菜单", True, GREEN_DIM
            )
        else:
            text = self.body_font.render("按 Esc 返回主菜单  |  按 Enter 重试", True, GREEN_DIM)
        tr = text.get_rect(center=(mid_x, y))
        screen.blit(text, tr)
