"""Main game class — state machine and top-level orchestration."""

import pygame
from config import *
from states.menu import MenuState
from states.briefing import BriefingState
from states.gameplay import GameplayState
from states.result import ResultState


class Game:
    """Manages game states and global resources."""

    def __init__(self, screen, font_family):
        self.screen = screen
        self.font_family = font_family
        self.fonts = self._load_fonts()

        self.current_mission = 0
        self.stats = {"shots_fired": 0, "hits": 0, "total_missions": 8}

        # Stack of states
        self.states = []
        self.push_state(MenuState(self))

    def _load_fonts(self):
        """Load needed font sizes."""
        fonts = {}
        ff = self.font_family
        for size in [12, 14, 16, 18, 20, 24, 32, 48]:
            try:
                # If font_family is a file path (ttf), use Font()
                if ff and (ff.endswith('.ttf') or ff.endswith('.otf')):
                    fonts[size] = pygame.font.Font(ff, size)
                else:
                    fonts[size] = pygame.font.SysFont(ff, size)
            except Exception:
                fonts[size] = pygame.font.Font(None, size)
        return fonts

    def push_state(self, state):
        self.states.append(state)

    def pop_state(self):
        if self.states:
            return self.states.pop()
        return None

    def switch_to(self, state):
        """Replace top state."""
        self.pop_state()
        self.push_state(state)

    def handle_event(self, event):
        if self.states:
            self.states[-1].handle_event(event)

    def update(self, dt):
        if self.states:
            self.states[-1].update(dt)

    def draw(self):
        if self.states:
            self.states[-1].draw()
