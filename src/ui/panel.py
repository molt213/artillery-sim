"""Right-side control panel for the gameplay state."""

import math
import pygame
from config import *


class ControlPanel:
    """Right-side panel — fire control inputs, tools, status display."""

    def __init__(self, game, gameplay):
        self.game = game
        self.gs = gameplay
        self.font = game.fonts[14]
        self.small_font = game.fonts[12]

        # Input field states
        self.editing_field = None  # "azimuth", "elevation"
        self.edit_buffer = ""
        self.azimuth = 0.0
        self.elevation = 45.0
        self.charge = 3
        self.ammo_type = "HE"
        self.time_scale_idx = 1  # default 1x

        # Knob dragging state
        self.knob_dragging = None  # "azimuth" or "elevation"

        # Tool toggle states
        self.tool_active = [False, False, False, False]

        # Stopwatch
        self.stopwatch_running = False
        self.stopwatch_time = 0.0  # seconds

    def get_rect(self):
        return pygame.Rect(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            self._handle_key(event)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            self._handle_mouse(event)
        elif event.type == pygame.MOUSEBUTTONUP:
            self._handle_mouse_up(event)
        elif event.type == pygame.MOUSEMOTION:
            self._handle_mouse_move(event)

    def _handle_key(self, event):
        if self.editing_field:
            if event.key == pygame.K_RETURN:
                self._apply_edit()
            elif event.key == pygame.K_ESCAPE:
                self.editing_field = None
                self.edit_buffer = ""
            elif event.key == pygame.K_BACKSPACE:
                self.edit_buffer = self.edit_buffer[:-1]
            elif event.unicode.isdigit() or event.unicode == '.':
                self.edit_buffer += event.unicode
            return

        if event.key == pygame.K_SPACE:
            # Toggle pause (handled in gameplay state)
            pass
        elif event.key == pygame.K_1:
            self.charge = 1
        elif event.key == pygame.K_2:
            self.charge = 2
        elif event.key == pygame.K_3:
            self.charge = 3
        elif event.key == pygame.K_4:
            self.charge = 4
        elif event.key == pygame.K_5:
            self.charge = 5
        elif event.key == pygame.K_q:
            self.ammo_type = "HE"
        elif event.key == pygame.K_w:
            self.ammo_type = "AP"
        elif event.key == pygame.K_e:
            self.ammo_type = "ILLUM"
        elif event.key == pygame.K_s:
            self._toggle_stopwatch()
        elif event.key == pygame.K_r and (pygame.key.get_mods() & pygame.KMOD_CTRL):
            self.stopwatch_time = 0.0
            self.stopwatch_running = False
        elif event.key == pygame.K_TAB:
            # Cycle time scale (skip pause=0)
            keys = sorted([k for k in TIME_SCALES.keys() if k != 0])
            idx = keys.index(self.time_scale_idx)
            self.time_scale_idx = keys[(idx + 1) % len(keys)]

    def _handle_mouse(self, event):
        mx, my = event.pos

        # Skip panel mouse events if any tool popup is open
        if (self.gs.firing_table.visible or
            self.gs.slide_rule.visible or
            self.gs.fire_control.visible):
            return

        # Check knob areas
        if self._is_on_azimuth_knob(mx, my):
            self.knob_dragging = "azimuth"
        elif self._is_on_elevation_knob(mx, my):
            self.knob_dragging = "elevation"

        if self._is_on_stopwatch_start(mx, my):
            self._toggle_stopwatch()
        elif self._is_on_stopwatch_reset(mx, my):
            self._reset_stopwatch()

        # Check input box clicks — initiate editing with empty buffer
        if self._is_on_azimuth_input(mx, my):
            self.editing_field = "azimuth"
            self.edit_buffer = ""
        elif self._is_on_elevation_input(mx, my):
            self.editing_field = "elevation"
            self.edit_buffer = ""
        elif self._is_on_fire_button(mx, my):
            self.gs.fire()
        elif self._is_on_charge_btn(mx, my):
            self._handle_charge_click(mx)
        elif self._is_on_ammo_btn(mx, my):
            self._handle_ammo_click(mx)
        elif self._is_on_tool_button(mx, my, 0):
            self.gs.toggle_tool(TOOL_PLOTTING_BOARD)
        elif self._is_on_tool_button(mx, my, 1):
            self.gs.toggle_tool(TOOL_FIRING_TABLE)
        elif self._is_on_tool_button(mx, my, 2):
            self.gs.toggle_tool(TOOL_SLIDE_RULE)
        elif self._is_on_tool_button(mx, my, 3):
            self.gs.toggle_tool(TOOL_FIRE_CONTROL)
        elif self._is_on_clear_button(mx, my):
            if hasattr(self.gs, 'plotting_board'):
                self.gs.plotting_board.lines.clear()
                self.gs.plotting_board.markers.clear()
                self.gs.plotting_board.status_message = "已清除所有标注"
        elif self._is_on_log_button(mx, my):
            if hasattr(self.gs, 'log_visible'):
                self.gs.log_visible = not self.gs.log_visible

    def _handle_mouse_up(self, event):
        if event.button == 1:
            self.knob_dragging = None

    def _handle_mouse_move(self, event):
        mx, my = event.pos
        if self.knob_dragging == "azimuth":
            # Calculate angle from panel center
            cx = PANEL_LEFT + PANEL_WIDTH // 2 - 30
            cy = PANEL_TOP + 155
            angle = math.degrees(math.atan2(mx - cx, -(my - cy)))
            self.azimuth = (angle + 360) % 360
        elif self.knob_dragging == "elevation":
            cx = PANEL_LEFT + PANEL_WIDTH // 2 - 30
            cy = PANEL_TOP + 215
            angle = math.degrees(math.atan2(mx - cx, -(my - cy)))
            self.elevation = max(0, min(90, (angle + 360) % 360))

    def _apply_edit(self):
        try:
            val = float(self.edit_buffer)
            if self.editing_field == "azimuth":
                self.azimuth = val % 360
            elif self.editing_field == "elevation":
                self.elevation = max(0, min(90, val))
        except ValueError:
            pass
        self.editing_field = None
        self.edit_buffer = ""

    def _is_on_azimuth_input(self, mx, my):
        bx = PANEL_LEFT + 75
        by = PANEL_TOP + 128
        return (bx <= mx <= bx + 85 and
                by <= my <= by + 22)

    def _is_on_elevation_input(self, mx, my):
        bx = PANEL_LEFT + 75
        by = PANEL_TOP + 188
        return (bx <= mx <= bx + 85 and
                by <= my <= by + 22)

    def _is_on_azimuth_knob(self, mx, my):
        cx = PANEL_LEFT + 195
        cy = PANEL_TOP + 139
        return math.hypot(mx - cx, my - cy) <= 20

    def _is_on_elevation_knob(self, mx, my):
        cx = PANEL_LEFT + 195
        cy = PANEL_TOP + 199
        return math.hypot(mx - cx, my - cy) <= 20

    def _is_on_fire_button(self, mx, my):
        bx = PANEL_LEFT + 20
        clear_btn_y = PANEL_TOP + 355 + len(TOOL_NAMES) * 28 + 4
        log_btn_y = clear_btn_y + 26
        by = log_btn_y + 30
        return (bx <= mx <= bx + PANEL_WIDTH - 40 and
                by <= my <= by + 40)

    def _is_on_tool_button(self, mx, my, idx):
        by = PANEL_TOP + 355 + idx * 28
        return (PANEL_LEFT + 10 <= mx <= PANEL_LEFT + PANEL_WIDTH - 10 and
                by <= my <= by + 24)

    def _is_on_charge_btn(self, mx, my):
        y = PANEL_TOP + 250
        if not (y <= my <= y + 22):
            return False
        for i in range(5):
            cx = PANEL_LEFT + 75 + i * 35
            if cx <= mx <= cx + 28:
                return True
        return False

    def _handle_charge_click(self, mx):
        y = PANEL_TOP + 250
        for i in range(5):
            cx = PANEL_LEFT + 75 + i * 35
            if cx <= mx <= cx + 28:
                self.charge = i + 1
                return

    def _is_on_ammo_btn(self, mx, my):
        y = PANEL_TOP + 288
        if not (y <= my <= y + 22):
            return False
        for i in range(3):
            cx = PANEL_LEFT + 55 + i * 65
            if cx <= mx <= cx + 50:
                return True
        return False

    def _handle_ammo_click(self, mx):
        for i, tp in enumerate(["HE", "AP", "ILLUM"]):
            cx = PANEL_LEFT + 55 + i * 65
            if cx <= mx <= cx + 50:
                self.ammo_type = tp
                return

    def _is_on_clear_button(self, mx, my):
        clear_y = PANEL_TOP + 355 + len(TOOL_NAMES) * 28 + 4
        return (PANEL_LEFT + 10 <= mx <= PANEL_LEFT + PANEL_WIDTH - 10 and
                clear_y <= my <= clear_y + 22)

    def _is_on_log_button(self, mx, my):
        log_y = PANEL_TOP + 355 + len(TOOL_NAMES) * 28 + 4 + 26
        return (PANEL_LEFT + 10 <= mx <= PANEL_LEFT + PANEL_WIDTH - 10 and
                log_y <= my <= log_y + 22)

    def draw(self, screen):
        x = PANEL_LEFT
        y = PANEL_TOP
        w = PANEL_WIDTH
        h = PANEL_HEIGHT

        # Panel background
        pygame.draw.rect(screen, BLACK, (x, y, w, h))
        pygame.draw.rect(screen, GREEN_DIM, (x, y, w, h), 1)

        # ── Mission Info ──
        mission = self.gs.mission
        title = self.font.render(f"第{self.gs.mission_index + 1}关: {mission['title']}", True, GREEN_BRIGHT)
        screen.blit(title, (x + 10, y + 10))

        # ── Fire Control Section ──
        fc_label = self.small_font.render("— 射击诸元 —", True, GREEN_DIM)
        screen.blit(fc_label, (x + 10, y + 50))

        # Azimuth row
        az_label = self.font.render("方位角", True, GREEN)
        screen.blit(az_label, (x + 10, y + 130))

        # Input box
        box_x = x + 75
        box_y = y + 128
        if self.editing_field == "azimuth":
            display = self.edit_buffer + ("▌" if self.edit_buffer else "▌")
            color = GREEN_BRIGHT
        else:
            display = f"{self.azimuth:.1f}°"
            color = GREEN
        pygame.draw.rect(screen, GREEN_DARK, (box_x, box_y, 85, 22), 1)
        rend = self.font.render(display, True, color)
        screen.blit(rend, (box_x + 4, box_y + 2))

        # Azimuth knob
        knob_cx = box_x + 120
        knob_cy = box_y + 11
        pygame.draw.circle(screen, GREEN_DIM, (knob_cx, knob_cy), 18, 1)
        # Knob indicator
        rad = math.radians(self.azimuth - 90)
        end_x = knob_cx + 14 * math.cos(rad)
        end_y = knob_cy + 14 * math.sin(rad)
        pygame.draw.line(screen, GREEN_BRIGHT, (knob_cx, knob_cy), (end_x, end_y), 2)
        pygame.draw.circle(screen, GREEN, (knob_cx, knob_cy), 3)

        # Elevation row
        el_label = self.font.render("高低角", True, GREEN)
        screen.blit(el_label, (x + 10, y + 190))

        if self.editing_field == "elevation":
            display = self.edit_buffer + ("▌" if self.edit_buffer else "▌")
            color = GREEN_BRIGHT
        else:
            display = f"{self.elevation:.1f}°"
            color = GREEN
        pygame.draw.rect(screen, GREEN_DARK, (box_x, y + 188, 85, 22), 1)
        rend = self.font.render(display, True, color)
        screen.blit(rend, (box_x + 4, y + 190))

        knob_cx = box_x + 120
        knob_cy = y + 199
        pygame.draw.circle(screen, GREEN_DIM, (knob_cx, knob_cy), 18, 1)
        rad = math.radians(self.elevation - 90)
        end_x = knob_cx + 14 * math.cos(rad)
        end_y = knob_cy + 14 * math.sin(rad)
        pygame.draw.line(screen, GREEN_BRIGHT, (knob_cx, knob_cy), (end_x, end_y), 2)
        pygame.draw.circle(screen, GREEN, (knob_cx, knob_cy), 3)

        # ── Stopwatch ──
        sw_x = x + 260
        sw_y = y + 125
        pygame.draw.rect(screen, BLACK, (sw_x, sw_y, 130, 75))
        pygame.draw.rect(screen, GREEN_DIM, (sw_x, sw_y, 130, 75), 1)

        # Timer display
        mins = int(self.stopwatch_time // 60)
        secs = int(self.stopwatch_time % 60)
        tenths = int((self.stopwatch_time * 10) % 10)
        time_str = f"{mins:02d}:{secs:02d}.{tenths}"
        time_color = GREEN_BRIGHT if self.stopwatch_running else GREEN
        rend = self.game.fonts[20].render(time_str, True, time_color)
        screen.blit(rend, (sw_x + 8, sw_y + 6))

        # Buttons
        btn_label = "■停止" if self.stopwatch_running else "▶开始"
        btn_color = GREEN if self.stopwatch_running else GREEN_BRIGHT
        pygame.draw.rect(screen, GREEN_DARK, (sw_x + 8, sw_y + 34, 48, 20), 1)
        rend = self.small_font.render(btn_label, True, btn_color)
        screen.blit(rend, (sw_x + 10, sw_y + 35))

        pygame.draw.rect(screen, GREEN_DARK, (sw_x + 60, sw_y + 34, 36, 20), 1)
        rend = self.small_font.render("复位", True, GREEN_DIM)
        screen.blit(rend, (sw_x + 63, sw_y + 35))

        # Key hint
        rend = self.small_font.render("S键启停", True, GREEN_DARK)
        screen.blit(rend, (sw_x + 8, sw_y + 58))

        # ── Charge selection ──
        charge_label = self.font.render("发射药", True, GREEN)
        screen.blit(charge_label, (x + 10, y + 250))
        for i in range(5):
            cx = x + 75 + i * 35
            cy = y + 250
            if i + 1 == self.charge:
                pygame.draw.rect(screen, GREEN, (cx, cy, 28, 22), 1)
                rend = self.small_font.render(f"{i + 1}", True, GREEN_BRIGHT)
            else:
                pygame.draw.rect(screen, GREEN_DARK, (cx, cy, 28, 22), 1)
                rend = self.small_font.render(f"{i + 1}", True, GREEN_DIM)
            screen.blit(rend, (cx + 10, cy + 4))

        # ── Ammo type ──
        ammo_label = self.font.render("弹种", True, GREEN)
        screen.blit(ammo_label, (x + 10, y + 290))
        for i, tp in enumerate(["HE", "AP", "ILLUM"]):
            cx = x + 55 + i * 65
            cy = y + 288
            if tp == self.ammo_type:
                pygame.draw.rect(screen, GREEN, (cx, cy, 50, 22), 1)
                rend = self.small_font.render(tp, True, GREEN_BRIGHT)
            else:
                pygame.draw.rect(screen, GREEN_DARK, (cx, cy, 50, 22), 1)
                rend = self.small_font.render(tp, True, GREEN_DIM)
            screen.blit(rend, (cx + 10, cy + 4))

        # ── Tool buttons ──
        pygame.draw.line(screen, GREEN_DARK, (x + 10, y + 325), (x + w - 10, y + 325), 1)
        tools_label = self.font.render("— 工具 —", True, GREEN_DIM)
        screen.blit(tools_label, (x + 10, y + 330))

        for i, tname in enumerate(TOOL_NAMES):
            by = y + 355 + i * 28
            is_active = self.gs.active_tool == i
            color = GREEN if is_active else GREEN_DIM
            border = GREEN_BRIGHT if is_active else GREEN_DARK
            pygame.draw.rect(screen, border, (x + 10, by, w - 20, 24), 1)
            marker = "▸" if is_active else " "
            label = self.small_font.render(f" {marker}{tname}", True, color)
            screen.blit(label, (x + 16, by + 4))

        # ── Clear annotations button ──
        clear_btn_y = y + 355 + len(TOOL_NAMES) * 28 + 4
        clear_label = self.small_font.render("  [清除标注]", True, GREEN_DIM)
        pygame.draw.rect(screen, GREEN_DARK, (x + 10, clear_btn_y, w - 20, 22), 1)
        screen.blit(clear_label, (x + 16, clear_btn_y + 3))

        # ── Log button ──
        log_btn_y = clear_btn_y + 26
        log_active = getattr(self.gs, 'log_visible', False)
        log_color = GREEN if log_active else GREEN_DIM
        log_border = GREEN_BRIGHT if log_active else GREEN_DARK
        log_label = self.small_font.render("  [战斗日志]", True, log_color)
        pygame.draw.rect(screen, log_border, (x + 10, log_btn_y, w - 20, 22), 1)
        screen.blit(log_label, (x + 16, log_btn_y + 3))

        # ── Fire button ──
        btn_y = log_btn_y + 30
        btn_rect = pygame.Rect(x + 20, btn_y, w - 40, 40)
        can_fire = (not self.gs.active_shell and
                    self.gs.ammo_he + self.gs.ammo_ap + self.gs.ammo_illum > 0)
        btn_color = GREEN_BRIGHT if can_fire else GREEN_DARK
        pygame.draw.rect(screen, btn_color, btn_rect, 2)
        btn_text = self.font.render("发  射", True, btn_color)
        tr = btn_text.get_rect(center=btn_rect.center)
        screen.blit(btn_text, tr)

        # ── Ammo status ──
        ammo_y = btn_y + 55
        pygame.draw.line(screen, GREEN_DARK, (x + 10, ammo_y - 8), (x + w - 10, ammo_y - 8), 1)
        ammo_text = f"HE:{self.gs.ammo_he}  AP:{self.gs.ammo_ap}  ILLUM:{self.gs.ammo_illum}  药包:{self.gs.charges}"
        rend = self.small_font.render(ammo_text, True, GREEN)
        screen.blit(rend, (x + 10, ammo_y))

        # ── Mission objectives ──
        obj_y = ammo_y + 28
        pygame.draw.line(screen, GREEN_DARK, (x + 10, obj_y - 4), (x + w - 10, obj_y - 4), 1)
        obj_hdr = self.font.render("— 任务进度 —", True, GREEN_DIM)
        screen.blit(obj_hdr, (x + 10, obj_y + 4))
        for i, obj in enumerate(mission.get('objectives', [])):
            done = i < self.gs.objectives_completed
            if done:
                marker = "☑"
                color = GREEN_DIM
            else:
                marker = "☐"
                color = GREEN_DARK
            # Truncate long names
            short_name = obj if len(obj) <= 16 else obj[:14] + ".."
            label = f"{marker} {short_name}"
            rend = self.small_font.render(label, True, color)
            screen.blit(rend, (x + 12, obj_y + 28 + i * 20))

        # ── Time scale indicator ──
        ts_y = obj_y + 28 + len(mission.get('objectives', [])) * 20 + 12
        ts_label = self.small_font.render(
            f"时间: {TIME_SCALE_NAMES[self.time_scale_idx]}",
            True, GREEN if self.time_scale_idx > 0 else GREEN_DIM)
        screen.blit(ts_label, (x + 10, ts_y))

    # ── Stopwatch ──

    def _toggle_stopwatch(self):
        """Start/stop the stopwatch."""
        self.stopwatch_running = not self.stopwatch_running

    def _reset_stopwatch(self):
        """Reset the stopwatch to 0."""
        self.stopwatch_time = 0.0
        self.stopwatch_running = False

    def _update_stopwatch(self, dt):
        """Update stopwatch time."""
        if self.stopwatch_running:
            self.stopwatch_time += dt

    def _is_on_stopwatch_start(self, mx, my):
        x = PANEL_LEFT + 268
        y = PANEL_TOP + 159
        return x <= mx <= x + 48 and y <= my <= y + 20

    def _is_on_stopwatch_reset(self, mx, my):
        x = PANEL_LEFT + 320
        y = PANEL_TOP + 159
        return x <= mx <= x + 36 and y <= my <= y + 20

    def get_fire_params(self):
        """Return current fire control parameters."""
        return {
            "azimuth": self.azimuth,
            "elevation": self.elevation,
            "charge": self.charge,
            "ammo_type": self.ammo_type,
        }
