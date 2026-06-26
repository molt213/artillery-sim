"""Main gameplay state — the core game loop."""

import pygame
import math
import random
import json
import os
import sys
from config import *
from missions.data import MISSIONS
from map.terrain import Terrain
from map.renderer import MapRenderer
from entities.projectile import Projectile
from ui.panel import ControlPanel
from tools.plotting_board import PlottingBoard
from tools.firing_table_viewer import FiringTableViewer
from tools.slide_rule import SlideRule
from tools.fire_control import FireControlComputer
from states.result import ResultState


class GameplayState:
    """The main gameplay screen — map, controls, and simulation."""

    def __init__(self, game, mission_index=0):
        self.game = game
        self.mission_index = mission_index
        self.mission = MISSIONS[mission_index]

        # Seed terrain deterministically per mission
        self.terrain = Terrain(seed=mission_index + 42)
        self.map_renderer = MapRenderer(game, self.terrain)

        # Player position
        self.howitzer_x = 1000.0
        self.howitzer_y = MAP_SIZE_M // 2

        # Parse targets from mission data
        self.targets = []
        for t in self.mission.get('targets', []):
            self.targets.append({
                "name": t['name'],
                "x_m": t['x_m'],
                "y_m": t['y_m'],
                "fixed": t.get('fixed', True),
                "armored": t.get('armored', False),
                "radius": t.get('radius', 20),
                "destroyed": False,
                "damaged": False,
                "identified": t.get('pre_identified', False),
                "progress": 0.0,  # for movement
                "path": None,  # movement path
            })

        # Moving target paths (phase 2+)
        self._init_movement_paths()

        # Ammo & supplies
        sup = self.mission.get('support', {})
        self.ammo_he = sup.get('HE', 10)
        self.ammo_ap = sup.get('AP', 4)
        self.charges = sup.get('charges', 16)

        # Fire control parameters (set by panel or auto-loaded)
        self.fire_azimuth = 0.0
        self.fire_elevation = 45.0
        self.fire_charge = 3
        self.fire_ammo_type = "HE"
        self.mission_start_time = 12 * 3600  # 12:00:00 in seconds

        # Shell state
        self.active_shell = None
        self.shell_trail = []
        self.impact_marker = None
        self.impact_radius = 0
        self.impact_timer = 0.0

        # Observer reports
        self.observer_reports = list(self.mission.get('observer_reports', []))
        self.current_report_idx = 0
        self.report_display = []  # shown in status bar

        # UI components
        self.panel = ControlPanel(game, self)
        self.plotting_board = PlottingBoard(game)
        self.firing_table = FiringTableViewer(game)
        self.slide_rule = SlideRule(game)
        self.fire_control = FireControlComputer(game)
        self.active_tool = None  # index or None
        self.show_observer_reports = True  # 默认打开

        # Time
        self.time_scale = 1.0  # current time multiplier
        self.time_scale_idx = 1
        self.paused = False
        self.game_time = 0.0

        # Mission progress
        self.objectives_completed = 0
        self.shots_fired = 0
        self.hits = 0
        self.mission_failed = False
        self.mission_complete = False
        self.mission_end_timer = 0

        # AI counter-battery (phase 3)
        self.counter_battery_timer = 0.0
        self.counter_battery_incoming = False
        self.counter_battery_shell = None
        self.alert_message = ""
        self.alert_timer = 0.0

        # Status messages
        self.status_messages = []
        self.log_visible = False
        self._add_status("系统就绪。按 Space 暂停/继续时间。")
        self.mouse_map_pos = None  # (x_m, y_m) when hovering over map
        self.move_mode = False  # Whether in move mode
        self.is_moving = False
        self.move_target_x = 0.0
        self.move_target_y = 0.0
        self.exit_confirm = False
        # Tutorial system (Mission 1 only)
        self.tutorial_active = (mission_index == 0)
        self.tutorial_step = 0
        self.tutorial_prompt = ""  # shown when player opens the tool
        self.ammo_illum = 1  # 1 illumination shell per mission
        self.illum_active = False
        self.illum_timer = 0.0
        self.illum_x = 0.0
        self.illum_y = 0.0
        self.illum_revealed = []  # target names revealed by illum

        # Position tool windows
        self._position_tools()

        # Initial observer report display
        self._show_initial_reports()

        # Build the map cache
        self.map_renderer.rebuild_cache()

    def _init_movement_paths(self):
        """Set up movement paths for non-fixed targets (phase 2+)."""
        ai_phase = self.mission.get('ai_phase', 1)
        if ai_phase >= 2:
            for t in self.targets:
                if not t['fixed']:
                    # Simple back-and-forth path along a line
                    t['path'] = {
                        'start_x': t['x_m'] - random.randint(200, 500),
                        'start_y': t['y_m'] - random.randint(100, 300),
                        'end_x': t['x_m'] + random.randint(200, 500),
                        'end_y': t['y_m'] + random.randint(100, 300),
                        'speed': random.uniform(2, 5),  # m/s
                        'forward': True,
                    }
                    t['progress'] = random.random()

    def _position_tools(self):
        """Position tool windows based on screen layout."""
        cx = PANEL_LEFT + PANEL_WIDTH // 2
        cy = PANEL_TOP + PANEL_HEIGHT // 2

        # Center the firing table on screen (it's wider than the panel)
        self.firing_table.x = (SCREEN_WIDTH - self.firing_table.width) // 2
        self.firing_table.y = (SCREEN_HEIGHT - self.firing_table.height) // 2 - 20

        self.slide_rule.x = PANEL_LEFT + 10
        self.slide_rule.y = PANEL_TOP + 50

        self.fire_control.x = PANEL_LEFT + 10
        self.fire_control.y = PANEL_TOP + 20

    def _show_initial_reports(self):
        """Display observer reports with separate fixed/moving sections."""
        reports = self.mission.get('observer_reports', [])
        targets = self.mission.get('targets', [])
        self.report_display = []

        # Check actual target types rather than naively splitting reports
        has_fixed = any(t.get('fixed', True) for t in targets)
        has_moving = any(not t.get('fixed', True) for t in targets)

        if len(targets) >= 2:
            n_obs = len(self.mission.get('observers', []))
            if has_fixed and has_moving:
                # Split: first N_obs reports correspond to fixed target(s), remaining to moving
                fixed_reports = reports[:n_obs] if n_obs > 0 else []
                moving_reports = reports[n_obs:] if len(reports) > n_obs else []

                if fixed_reports:
                    self.report_display.append(("section", "— 固定目标 —"))
                    for r in fixed_reports:
                        self.report_display.append(("data", f"  {r['obs']}: AZ {r['azimuth']}°"))

                if moving_reports:
                    self.report_display.append(("section", "— 移动目标 —"))
                    for r in moving_reports:
                        self.report_display.append(("data", f"  {r['obs']}: AZ {r['azimuth']}°"))
            else:
                # All same type: just list all reports
                label = "— 固定目标 —" if has_fixed else "— 移动目标 —"
                self.report_display.append(("section", label))
                for r in reports:
                    self.report_display.append(("data", f"  {r['obs']}: AZ {r['azimuth']}°"))
        else:
            # Single target: just list all reports
            for r in reports:
                self.report_display.append(("data", f"{r['obs']}: AZ {r['azimuth']}°"))

    def _add_status(self, msg):
        self.status_messages.append(msg)
        if len(self.status_messages) > 20:
            self.status_messages.pop(0)

    # ── Event Handling ──

    def handle_event(self, event):
        if self.mission_complete or self.mission_failed:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_SPACE):
                    self._end_mission()
            return

        popup_open = (self.firing_table.visible or
                      self.slide_rule.visible or
                      self.fire_control.visible)

        # Plotting board gets first dibs on map events (it's a mode, not a popup)
        if self.active_tool == TOOL_PLOTTING_BOARD:
            self.plotting_board.handle_event(event)

        # Popup tools handle their own events
        if self.firing_table.visible:
            self.firing_table.handle_event(event)
        if self.slide_rule.visible:
            self.slide_rule.handle_event(event)
        if self.fire_control.visible:
            self.fire_control.handle_event(event)

        # Panel events (panel skips mouse when popups are open)
        self.panel.handle_event(event)

        # Global key events
        if event.type == pygame.KEYDOWN:
            if self.fire_control.visible and event.key == pygame.K_TAB:
                return  # Tab is for the FC computer, not time scale
            self._handle_global_key(event)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if not popup_open:
                self._handle_map_click(event)
        elif event.type == pygame.MOUSEMOTION:
            self._update_mouse_map_pos(event.pos)

    def _handle_global_key(self, event):
        if event.key == pygame.K_SPACE:
            self.paused = not self.paused
            self._add_status("时间暂停" if self.paused else "时间继续")
        elif event.key == pygame.K_TAB:
            # Cycle time scale (skip pause=0)
            keys = sorted([k for k in TIME_SCALES.keys() if k != 0])
            idx = keys.index(self.time_scale_idx)
            self.time_scale_idx = keys[(idx + 1) % len(keys)]
            self.time_scale = TIME_SCALES[self.time_scale_idx]
            self._add_status(f"时间倍率: {TIME_SCALE_NAMES[self.time_scale_idx]}")
        elif event.key == pygame.K_f:
            self.fire()
        elif event.key == pygame.K_l:
            self.log_visible = not self.log_visible
        elif event.key == pygame.K_m and not self.active_shell and not self.mission_complete and not self.is_moving:
            self.move_mode = not self.move_mode
            if self.move_mode:
                self._add_status("转移阵地模式：点击地图上的新位置")
            else:
                self._add_status("取消转移")
        elif event.key == pygame.K_h:
            self._add_status("帮助: Space=暂停  Tab=倍率  F=发射  L=日志  Enter=输入确认  Esc=关闭面板")
        elif event.key == pygame.K_ESCAPE:
            if self.active_tool is not None:
                self._deactivate_tool()
            elif self.firing_table.visible:
                self.firing_table.visible = False
            elif self.slide_rule.visible:
                self.slide_rule.visible = False
            elif self.fire_control.visible:
                self.fire_control.visible = False
            elif self.log_visible:
                self.log_visible = False
            elif not self.exit_confirm:
                self.exit_confirm = True
                pass
            else:
                self.exit_confirm = False
        elif event.key == pygame.K_y and self.exit_confirm:
            self._save_progress()
            while self.game.states:
                self.game.pop_state()
            from states.menu import MenuState
            self.game.push_state(MenuState(self.game))
        elif event.key == pygame.K_n and self.exit_confirm:
            self.exit_confirm = False
            self._add_status("取消退出")
        elif event.key == pygame.K_o:
            # Toggle observer report overlay
            self.show_observer_reports = not self.show_observer_reports
        elif event.key == pygame.K_r:
            # Retry mission
            self._retry_mission()

    def _handle_map_click(self, event):
        """Handle clicks on the map area."""
        mx, my = event.pos
        if not (MAP_LEFT <= mx <= MAP_LEFT + MAP_WIDTH and
                MAP_TOP <= my <= MAP_TOP + MAP_HEIGHT):
            return

        # If plotting board is active, it already handles clicks
        if self.active_tool == TOOL_PLOTTING_BOARD:
            return

        # Click on observer shows report
        for obs in self.mission.get('observers', []):
            ox = MAP_LEFT + obs['x_m'] * M_TO_PIXEL_X
            oy = MAP_TOP + obs['y_m'] * M_TO_PIXEL_Y
            if math.hypot(mx - ox, my - oy) < 12:
                # Show this observer's reports
                for r in self.mission.get('observer_reports', []):
                    if r['obs'] == obs['name']:
                        self._add_status(f"{r['obs']}: 方位角 {r['azimuth']}°")
                break

        # Check if in move mode
        if self.move_mode:
            x_m, y_m = self.map_renderer.screen_to_world(mx, my)
            dist = math.hypot(x_m - self.howitzer_x, y_m - self.howitzer_y)
            if dist < 2000:
                self.move_target_x = x_m
                self.move_target_y = y_m
                self.is_moving = True
                self.move_mode = False
                self.counter_battery_timer = 0
                self.counter_battery_incoming = False
                move_time = dist / HOWITZER_MOVE_SPEED
                self._add_status(f"正在转移至 ({x_m:.0f}, {y_m:.0f})，需{int(move_time)}秒")
                self.map_renderer.needs_redraw = True
            else:
                self._add_status("转移距离不能超过2000m")
            return

    def _update_mouse_map_pos(self, pos):
        """Update mouse map coordinates on hover."""
        mx, my = pos
        if (MAP_LEFT <= mx <= MAP_LEFT + MAP_WIDTH and
                MAP_TOP <= my <= MAP_TOP + MAP_HEIGHT):
            x_m = (mx - MAP_LEFT) / M_TO_PIXEL_X
            y_m = (my - MAP_TOP) / M_TO_PIXEL_Y
            if 0 <= x_m <= MAP_SIZE_M and 0 <= y_m <= MAP_SIZE_M:
                h = self.terrain.get_height_at(x_m, y_m)
                self.mouse_map_pos = (x_m, y_m, h)
                return
        self.mouse_map_pos = None

    # ── Tool Management ──

    def toggle_tool(self, tool_idx):
        if self.active_tool == tool_idx:
            self._deactivate_tool()
        else:
            self._activate_tool(tool_idx)

    def _activate_tool(self, tool_idx):
        self._deactivate_tool()  # deactivate current first
        self.active_tool = tool_idx
        if tool_idx == TOOL_PLOTTING_BOARD:
            self.plotting_board.activate()
            self._add_status("射击图板已打开")
        elif tool_idx == TOOL_FIRING_TABLE:
            self.firing_table.toggle()
            self.active_tool = None  # not a persistent mode
        elif tool_idx == TOOL_SLIDE_RULE:
            self.slide_rule.set_params(5000, 45)
            self.slide_rule.toggle()
            self.active_tool = None
        elif tool_idx == TOOL_FIRE_CONTROL:
            self.fire_control.toggle()
            self.active_tool = None

    def _deactivate_tool(self):
        if self.active_tool == TOOL_PLOTTING_BOARD:
            self.plotting_board.deactivate()
        self.active_tool = None

    # ── Firing ──

    def fire(self):
        """Execute a fire mission."""
        if self.active_shell:
            self._add_status("炮弹已在飞行中！")
            return

        if self.is_moving:
            self._add_status("火炮正在转移中，无法射击！")
            return

        if self.ammo_he + self.ammo_ap + self.ammo_illum <= 0:
            self._add_status("弹药耗尽！")
            return

        # Get current params from panel
        params = self.panel.get_fire_params()
        self.fire_azimuth = params['azimuth']
        self.fire_elevation = params['elevation']
        self.fire_charge = params['charge']
        self.fire_ammo_type = params['ammo_type']

        # Consume ammo
        if self.fire_ammo_type == "HE" and self.ammo_he > 0:
            self.ammo_he -= 1
        elif self.fire_ammo_type == "AP" and self.ammo_ap > 0:
            self.ammo_ap -= 1
        elif self.fire_ammo_type == "ILLUM" and self.ammo_illum > 0:
            self.ammo_illum -= 1
        else:
            self._add_status(f"没有{self.fire_ammo_type}弹了！")
            return

        if self.charges > 0:
            self.charges -= 1
        else:
            self._add_status("发射药包耗尽了！")
            return

        # Create shell
        self.active_shell = Projectile(
            self.howitzer_x, self.howitzer_y,
            self.fire_azimuth, self.fire_elevation,
            self.fire_charge, self.fire_ammo_type
        )
        self.impact_marker = None
        self.shots_fired += 1

        self.shell_trail = [(
            self.howitzer_x * M_TO_PIXEL_X,
            self.howitzer_y * M_TO_PIXEL_Y
        )]

        self._add_status(
            f"发射！ {self.fire_ammo_type} 弹  方位角 {self.fire_azimuth:.1f}°  "
            f"高低角 {self.fire_elevation:.1f}°  发射药 {self.fire_charge}号"
        )

        # Auto-unpause briefly so shell can fly
        if self.paused and self.time_scale == 0:
            self.time_scale_idx = 1
            self.time_scale = TIME_SCALES[1]
            self.paused = False

        # Start counter-battery timer (phase 3)
        if self.mission.get('ai_phase', 1) >= 3:
            self.counter_battery_timer = 120 + random.uniform(0, 60)  # 2-3 min

    # ── Update ──

    def update(self, dt):
        if self.mission_complete or self.mission_failed:
            return

        # Accumulate game time
        scale = 0 if self.paused else self.time_scale
        game_dt = dt * scale

        if scale > 0:
            self.game_time += game_dt

        # Update shell
        self._update_shell(game_dt)

        # Update targets
        self._update_targets(game_dt)

        # Update observer reports for moving targets
        self._update_observer_reports()

        # Run tutorial (Mission 1 only)
        self._run_tutorial()

        # Update counter-battery
        self._update_counter_battery(game_dt)

        # Update impact display
        if self.impact_timer > 0:
            self.impact_timer -= dt
            if self.impact_timer <= 0:
                self.impact_marker = None

        # Update illumination timer
        if self.illum_active:
            self.illum_timer -= dt
            if self.illum_timer <= 0:
                self.illum_active = False
                # Hide targets that were revealed by illum
                for t in self.targets:
                    if t['name'] in self.illum_revealed and not t.get('pre_identified', False):
                        t['identified'] = False
                self.illum_revealed = []

        # Update alert timer
        if self.alert_timer > 0:
            self.alert_timer -= dt
            if self.alert_timer <= 0:
                self.alert_message = ""

        # Update tool positions (in case layout changes)
        self._position_tools()

        # Update firing table scroll
        self.firing_table.update()

        # Update howitzer movement
        if self.is_moving and scale > 0:
            dx = self.move_target_x - self.howitzer_x
            dy = self.move_target_y - self.howitzer_y
            dist = math.hypot(dx, dy)
            step = HOWITZER_MOVE_SPEED * game_dt
            if step >= dist:
                self.howitzer_x = self.move_target_x
                self.howitzer_y = self.move_target_y
                self.is_moving = False
                self._add_status("阵地转移完成，可以继续射击")
                self.map_renderer.needs_redraw = True
            else:
                self.howitzer_x += dx / dist * step
                self.howitzer_y += dy / dist * step
                self.map_renderer.needs_redraw = True

        # Sync panel time scale (don't overwrite user input values)
        self.panel.time_scale_idx = self.time_scale_idx

        # Update panel stopwatch
        if not self.paused and scale > 0:
            self.panel._update_stopwatch(dt)

        # Check ammo depletion failure
        if self.ammo_he + self.ammo_ap + self.ammo_illum <= 0 and not self.active_shell:
            failed = True
            for t in self.targets:
                if not t['destroyed']:
                    failed = False
                    break
            if not failed:
                self.mission_failed = True
                self._add_status("弹药耗尽！任务失败。按 Enter 重试")
                self.alert_message = "▌ 任务失败 — 弹药耗尽 ▌"
                self.alert_timer = 5.0
                self.mission_end_timer = 3.0

        # Check mission complete
        if not self.mission_complete and not self.mission_failed:
            all_done = all(t['destroyed'] for t in self.targets)
            if all_done:
                self.mission_complete = True
                # Mark all objectives as completed
                self.objectives_completed = len(self.mission.get('objectives', []))
                self._add_status("所有目标已摧毁！任务完成！")
                self.alert_message = "▌ 任务完成！▌"
                self.alert_timer = 8.0
                self.mission_end_timer = 2.0

        # Auto-transition to result screen
        if self.mission_end_timer > 0:
            self.mission_end_timer -= dt
            if self.mission_end_timer <= 0:
                if self.mission_complete:
                    self._end_mission()
                elif self.mission_failed:
                    self._end_mission()
                self.mission_end_timer = 0

    def _update_shell(self, dt):
        if not self.active_shell:
            return

        self.active_shell.update(dt)
        sx, sy = self.active_shell.get_screen_pos()

        # Record trail
        self.shell_trail.append((sx, sy))
        if len(self.shell_trail) > 500:
            self.shell_trail.pop(0)

        if self.active_shell.impacted:
            # Process impact
            kill_r, dmg_r = self.active_shell.get_explosion_radius()
            ix = self.active_shell.impact_x
            iy = self.active_shell.impact_y

            self.impact_marker = (
                ix * M_TO_PIXEL_X,
                iy * M_TO_PIXEL_Y
            )
            self.impact_radius = dmg_r
            self.impact_timer = 3.0

            self._add_status(
                f"炮弹落地！落点: ({ix:.0f}, {iy:.0f})"
            )

            # Check hits on all targets
            hit_any = False
            for t in self.targets:
                if t['destroyed']:
                    continue
                hit, dmg_type = self.active_shell.check_target_hit(t['x_m'], t['y_m'])
                if hit:
                    hit_any = True
                    if dmg_type == "kill":
                        t['destroyed'] = True
                        self.hits += 1
                        self.objectives_completed += 1
                        self._add_status(
                            f"▸ {t['name']} — 直接摧毁！"
                        )
                        # Screen flash alert
                        self.alert_message = f"▌ {t['name']} — 已摧毁 ▌"
                        self.alert_timer = 3.0
                    else:
                        t['damaged'] = True
                        self._add_status(
                            f"▸ {t['name']} — 受损（需补射）"
                        )
                else:
                    # Report deviation
                    dx = ix - t['x_m']
                    dy = iy - t['y_m']
                    dev = math.hypot(dx, dy)
                    if dev < dmg_r * 2:
                        dir_str = ""
                        if abs(dx) > abs(dy):
                            dir_str = "偏" + ("右" if dx > 0 else "左")
                        else:
                            dir_str = "偏" + ("近" if dy > 0 else "远")
                        self._add_status(
                            f"  {t['name']} — {dir_str} {dev:.0f}m"
                        )

            if not hit_any:
                self._add_status("  未命中任何目标。")

            # Illumination shell — reveal targets
            if self.fire_ammo_type == "ILLUM":
                self.illum_active = True
                self.illum_timer = ILLUM_DURATION
                self.illum_x = ix
                self.illum_y = iy
                self.illum_revealed = []
                for t in self.targets:
                    dist = math.hypot(ix - t['x_m'], iy - t['y_m'])
                    if dist <= ILLUM_RADIUS and not t['destroyed']:
                        t['identified'] = True
                        self.illum_revealed.append(t['name'])
                self._add_status(f"照明弹点亮！{len(self.illum_revealed)}个目标被发现")

            self.active_shell = None

    def _update_targets(self, dt):
        """Update target positions (moving targets)."""
        ai_phase = self.mission.get('ai_phase', 1)
        if ai_phase < 2:
            return

        for t in self.targets:
            if t['destroyed'] or not t.get('path'):
                continue

            path = t['path']
            speed = path['speed'] * dt

            if path['forward']:
                t['progress'] += speed / math.hypot(
                    path['end_x'] - path['start_x'],
                    path['end_y'] - path['start_y']
                )
                if t['progress'] >= 1.0:
                    t['progress'] = 1.0
                    path['forward'] = False
            else:
                t['progress'] -= speed / math.hypot(
                    path['end_x'] - path['start_x'],
                    path['end_y'] - path['start_y']
                )
                if t['progress'] <= 0.0:
                    t['progress'] = 0.0
                    path['forward'] = True

            # Interpolate position
            t['x_m'] = (path['start_x'] +
                        (path['end_x'] - path['start_x']) * t['progress'])
            t['y_m'] = (path['start_y'] +
                        (path['end_y'] - path['start_y']) * t['progress'])

    def _update_observer_reports(self):
        """Update observer bearings for moving targets."""
        ai_phase = self.mission.get('ai_phase', 1)
        if ai_phase < 2:
            return  # only needed for moving targets

        obs_list = self.mission.get('observers', [])
        if not obs_list:
            return

        # Find the first non-destroyed target with movement
        moving_target = None
        for t in self.targets:
            if not t['destroyed'] and t.get('path'):
                moving_target = t
                break

        if not moving_target:
            return

        tx, ty = moving_target['x_m'], moving_target['y_m']

        # Update report display with current bearings
        new_reports = []
        for i, obs in enumerate(obs_list):
            dx = tx - obs['x_m']
            dy = ty - obs['y_m']
            az = (math.degrees(math.atan2(dx, -dy)) + 360) % 360
            new_reports.append(f"{obs['name']}: AZ {az:.0f}°")

        # Update only the moving-target section of report_display
        in_moving = False
        for i, item in enumerate(self.report_display):
            if not isinstance(item, tuple):
                continue
            lt, text = item
            if lt == "section" and "移动" in text:
                in_moving = True
                continue
            if lt == "section" and "移动" not in text:
                in_moving = False
                continue
            if in_moving and lt == "data":
                obs_name = text.strip().split(":")[0].strip()
                for obs in obs_list:
                    if obs['name'] == obs_name:
                        dx = tx - obs['x_m']
                        dy = ty - obs['y_m']
                        new_az = (math.degrees(math.atan2(dx, -dy)) + 360) % 360
                        self.report_display[i] = ("data", f"  {obs['name']}: AZ {new_az:.0f}°")
                        break

    def _update_counter_battery(self, dt):
        """Handle counter-battery fire (phase 3)."""
        if self.mission.get('ai_phase', 1) < 3:
            return

        # Timer counts down after player fires
        if self.counter_battery_timer > 0:
            self.counter_battery_timer -= dt
            if self.counter_battery_timer <= 0 and self.counter_battery_incoming:
                # Counter-battery shell arrives!
                self._add_status("⚠ 敌军反炮兵火力来袭！")
                self.alert_message = "⚠ 反炮兵火力！"
                self.alert_timer = 3.0

                # Check if counter-battery hits the player
                c_x = self.howitzer_x
                c_y = self.howitzer_y
                # Dispersion
                spread = 30  # meters
                hit_x = c_x + random.gauss(0, spread)
                hit_y = c_y + random.gauss(0, spread)

                # Show impact near player
                self.impact_marker = (
                    hit_x * M_TO_PIXEL_X,
                    hit_y * M_TO_PIXEL_Y
                )
                self.impact_radius = 40
                self.impact_timer = 3.0

                # Check if player is hit
                dist = math.hypot(hit_x - c_x, hit_y - c_y)
                if dist < 25:
                    self.mission_failed = True
                    self._add_status("被敌军反炮兵火力命中！任务失败。")
                    self.alert_message = "你被击中了！任务失败！"
                    self.alert_timer = 5.0

                self.counter_battery_incoming = False
                self.counter_battery_timer = 0

            elif self.counter_battery_timer <= 0 and not self.counter_battery_incoming:
                self.counter_battery_incoming = True
                self.counter_battery_timer = 30 + random.uniform(0, 15)  # 30-45s for shell to arrive
                self._add_status("⚠ 敌军炮位雷达已定位我方阵地，炮弹来袭！")
                self.alert_message = "⚠ 反炮弹道已解算，立即转移！"
                self.alert_timer = 3.0

    # ── Mission End ──

    def _end_mission(self):
        """Transition to result screen."""
        success = self.mission_complete
        accuracy = 0
        if self.shots_fired > 0:
            accuracy = int(self.hits / self.shots_fired * 100)

        self.game.switch_to(ResultState(
            self.game, self.mission_index, success,
            {"shots_fired": self.shots_fired, "hits": self.hits,
             "accuracy": f"{accuracy}%"}
        ))

    def _retry_mission(self):
        """Restart the current mission."""
        # Pop this state and push a fresh one
        self.game.pop_state()
        self.game.push_state(GameplayState(self.game, self.mission_index))

    # ── Save / Load ──

    def _save_progress(self):
        """Save current mission progress to save.json."""
        if self.mission_complete:
            save_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), 'save.json')
            try:
                with open(save_path, 'w') as f:
                    json.dump({"last_mission": self.mission_index}, f)
            except (OSError, IOError) as e:
                self._add_status(f"存档失败: {e}")

    # ── Tutorial ──

    def _run_tutorial(self):
        """Step-by-step tutorial for Mission 1."""
        if not self.tutorial_active:
            return
        step = self.tutorial_step

        if step == 0:
            self.tutorial_prompt = "【教程】欢迎！Obs-A和Obs-B提供了目标的方位角。\n打开「射击图板」(点击右侧面板或按快捷键)来标定目标位置。"
            if self.active_tool == TOOL_PLOTTING_BOARD:
                self.tutorial_step = 1

        elif step == 1:
            self.tutorial_prompt = "【教程】从 Obs-A 位置拖拽画一条方向线。\n方向角应接近 18°。试试看！"
            if len(self.plotting_board.lines) >= 1:
                self.tutorial_step = 2

        elif step == 2:
            self.tutorial_prompt = "【教程】好！现在从 Obs-B 位置再画一条方向线（194°）。\n两条线的交叉点就是目标位置。"
            if len(self.plotting_board.lines) >= 2:
                self.tutorial_step = 3

        elif step == 3:
            self.tutorial_prompt = "【教程】现在从火炮位置(PL-66)到交叉点画一条方向线。\n这条线会告诉你从火炮到目标的方位角和距离。\n线上会显示类似 A:76° D:4123m 的读数。"
            if len(self.plotting_board.lines) >= 3:
                self.tutorial_step = 4

        elif step == 4:
            self.tutorial_prompt = "【教程】你已经知道目标距离约4100m。\n打开「射表」工具（点击右侧面板的按钮）。\n在3号发射药一栏找到4100m对应的低射界角度（约18°）。"
            if self.firing_table.visible:
                self.tutorial_step = 5

        elif step == 5:
            self.tutorial_prompt = "【教程】射表显示：在3号发射药、约4100m距离时，\n低射界高低角约18°，飞行时间约16秒。\n按 Esc 关闭射表，打开「火控计算机」。"
            if self.fire_control.visible:
                self.tutorial_step = 6

        elif step == 6:
            self.tutorial_prompt = "【教程】火控计算机已填入目标坐标。\n按 Enter 计算射击诸元。"
            # Check if they pressed Enter to calculate
            if hasattr(self.fire_control, 'range_m') and self.fire_control.range_m > 100:
                self.tutorial_step = 7

        elif step == 7:
            self.tutorial_prompt = "【教程】火控计算机显示了计算结果！\n再按一次 Enter 将诸元装定到火炮。"
            if self.panel.azimuth > 10 or not self.fire_control.visible:
                self.tutorial_step = 8

        elif step == 8:
            self.tutorial_prompt = "【教程】诸元已装定！检查面板：\n方位角≈76°, 高低角≈18°, 发射药=3号, 弹种=HE\n按 F 或点击「发射」按钮！"
            if self.active_shell:
                self.tutorial_step = 9

        elif step == 9:
            self.tutorial_prompt = "【教程】炮弹已出膛！观察绿色轨迹直到落点。"
            if self.impact_marker:
                self.tutorial_step = 10

        elif step == 10:
            self.tutorial_prompt = "【教程】任务完成！按 Enter 进入下一关。"
            self.tutorial_active = False

    # ── Drawing ──

    def draw(self):
        screen = self.game.screen

        # Draw top bar
        self._draw_top_bar(screen)

        # Draw map
        self.map_renderer.draw(screen)

        # Draw move mode overlay
        if self.move_mode:
            # Highlight valid area around howitzer
            cx = MAP_LEFT + self.howitzer_x * M_TO_PIXEL_X
            cy = MAP_TOP + self.howitzer_y * M_TO_PIXEL_Y
            radius_px = int(2000 * M_TO_PIXEL_X)
            pygame.draw.circle(screen, GREEN_DARK, (int(cx), int(cy)), radius_px, 1)
            hint = self.game.fonts[14].render("点击地图选择新阵地 (范围2000m)", True, GREEN_BRIGHT)
            r = hint.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT-60))
            screen.blit(hint, r)

        # Draw mouse map coordinates overlay
        if self.mouse_map_pos:
            x_m, y_m, h = self.mouse_map_pos
            coord_text = f"X:{x_m:6.0f}  Y:{y_m:6.0f}  H:{h:5.1f}m"
            rend = self.game.fonts[12].render(coord_text, True, GREEN_BRIGHT)
            # Bottom-left of map area
            screen.blit(rend, (MAP_LEFT + 8, MAP_TOP + MAP_HEIGHT - 18))

        # Draw observer report overlay
        if self.show_observer_reports and self.report_display:
            self._draw_observer_overlay(screen)

        # Draw control panel
        self.panel.draw(screen)

        # Draw tool windows on top
        self.firing_table.draw(screen)
        self.slide_rule.draw(screen)
        self.fire_control.draw(screen)

        # Draw log viewer
        if self.log_visible:
            self._draw_log_viewer(screen)

        # Draw illumination circle
        if self.illum_active:
            cx = MAP_LEFT + self.illum_x * M_TO_PIXEL_X
            cy = MAP_TOP + self.illum_y * M_TO_PIXEL_Y
            radius_px = int(ILLUM_RADIUS * M_TO_PIXEL_X)
            # Outer glow
            for r in range(radius_px, radius_px + 20, 2):
                alpha = max(0, 100 - (r - radius_px) * 5)
                pygame.draw.circle(screen, (0, min(alpha, 200), 0),
                                 (int(cx), int(cy)), r, 1)
            pygame.draw.circle(screen, GREEN_BRIGHT, (int(cx), int(cy)), radius_px, 2)
            # Timer text
            illum_text = self.game.fonts[12].render(
                f"照明弹 {self.illum_timer:.0f}s", True, GREEN_BRIGHT)
            screen.blit(illum_text, (cx - 30, cy + radius_px + 10))

        # Draw alert message
        if self.alert_message and self.alert_timer > 0:
            self._draw_alert(screen)

        # Draw mission end prompt (blinking)
        if self.mission_complete or self.mission_failed:
            if int(self.game_time * 3) % 2 == 0:
                prompt = "按 Enter 继续" if self.mission_complete else "按 Enter 重试"
                rend = self.game.fonts[16].render(prompt, True, GREEN_BRIGHT)
                r = rend.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 45))
                screen.blit(rend, r)

        # Draw exit confirmation popup (centered)
        if self.exit_confirm:
            pw, ph = 400, 150
            px = (SCREEN_WIDTH - pw) // 2
            py = (SCREEN_HEIGHT - ph) // 2
            pygame.draw.rect(screen, BLACK, (px, py, pw, ph))
            pygame.draw.rect(screen, GREEN_BRIGHT, (px, py, pw, ph), 2)
            txt1 = self.game.fonts[18].render("确认退出当前任务？", True, GREEN_BRIGHT)
            r1 = txt1.get_rect(center=(SCREEN_WIDTH // 2, py + 45))
            screen.blit(txt1, r1)
            txt2 = self.game.fonts[16].render("Y = 退出到主菜单     N = 取消", True, GREEN)
            r2 = txt2.get_rect(center=(SCREEN_WIDTH // 2, py + 85))
            screen.blit(txt2, r2)
            txt3 = self.game.fonts[12].render("未完成的进度将丢失", True, GREEN_DARK)
            r3 = txt3.get_rect(center=(SCREEN_WIDTH // 2, py + 115))
            screen.blit(txt3, r3)

        # Draw tutorial overlay
        if self.tutorial_active and self.tutorial_prompt:
            self._draw_tutorial_overlay(screen)

        # Draw status bar
        self._draw_status_bar(screen)

        # Plotting board status shown in a dedicated spot
        self.plotting_board_status = ""
        if self.active_tool == TOOL_PLOTTING_BOARD:
            self.plotting_board_status = self.plotting_board.get_status()

    def _draw_top_bar(self, screen):
        """Draw the top header bar."""
        bar_rect = pygame.Rect(0, 0, SCREEN_WIDTH, TOP_BAR_HEIGHT)
        pygame.draw.rect(screen, BLACK, bar_rect)
        pygame.draw.line(screen, GREEN_DIM, (0, TOP_BAR_HEIGHT), (SCREEN_WIDTH, TOP_BAR_HEIGHT), 1)

        header = f"  炮兵火控系统 v1.0  |  赤峰山战役  |  第{self.mission_index + 1}关: {self.mission['title']}"
        rend = self.game.fonts[14].render(header, True, GREEN_DIM)
        screen.blit(rend, (10, 8))

        # Game clock — starts at 12:00:00, flows with time acceleration
        total_sec = self.mission_start_time + self.game_time
        hours = int(total_sec // 3600) % 24
        mins = int((total_sec % 3600) // 60)
        secs = int(total_sec % 60)
        clock_str = f"{hours:02d}:{mins:02d}:{secs:02d}"

        paused_str = "暂停" if self.paused else "运行中"
        time_str = f"{TIME_SCALE_NAMES[self.time_scale_idx]}  {clock_str}  {paused_str}"
        rend = self.game.fonts[14].render(time_str, True, GREEN_BRIGHT if not self.paused else GREEN_DIM)
        r = rend.get_rect(right=SCREEN_WIDTH - 10, centery=TOP_BAR_HEIGHT // 2)
        screen.blit(rend, r)

    def _draw_status_bar(self, screen):
        """Draw the bottom status/message bar."""
        bar_y = SCREEN_HEIGHT - STATUS_BAR_HEIGHT
        bar_rect = pygame.Rect(0, bar_y, SCREEN_WIDTH, STATUS_BAR_HEIGHT)
        pygame.draw.rect(screen, BLACK, bar_rect)
        pygame.draw.line(screen, GREEN_DIM, (0, bar_y), (SCREEN_WIDTH, bar_y), 1)

        # Show last 2-3 status messages
        recent = self.status_messages[-3:] if len(self.status_messages) >= 3 else self.status_messages
        y_offset = 4
        for msg in recent:
            rend = self.game.fonts[12].render(f"  {msg}", True, GREEN_DIM)
            screen.blit(rend, (5, bar_y + y_offset))
            y_offset += 14

        # Plotting board status (if active)
        if hasattr(self, 'plotting_board_status') and self.plotting_board_status:
            rend = self.game.fonts[12].render(f"  ✎ {self.plotting_board_status}", True, GREEN)
            screen.blit(rend, (5, bar_y + y_offset))

        # Key hints at bottom right
        hints = "Space暂停 Tab倍率 F发射 L日志 O观察哨 M转移 R重试"
        rend = self.game.fonts[12].render(hints, True, GREEN_DARK)
        r = rend.get_rect(right=SCREEN_WIDTH - 10, centery=bar_y + STATUS_BAR_HEIGHT // 2)
        screen.blit(rend, r)

    def _draw_observer_overlay(self, screen):
        """Draw observer reports as an overlay in the corner."""
        x = MAP_LEFT + 10
        y = MAP_TOP + 10

        # Calculate height based on number of lines
        total_lines = len(self.report_display)
        bg_rect = pygame.Rect(x, y, 280, 25 + total_lines * 18)
        pygame.draw.rect(screen, BLACK, bg_rect)
        pygame.draw.rect(screen, GREEN_DARK, bg_rect, 1)

        title = self.game.fonts[12].render("— 观察哨报告 —", True, GREEN_BRIGHT)
        screen.blit(title, (x + 5, y + 3))

        y_off = y + 22
        for line_type, text in self.report_display:
            if line_type == "section":
                rend = self.game.fonts[12].render(text, True, GREEN_BRIGHT)
            else:
                rend = self.game.fonts[12].render(text, True, GREEN)
            screen.blit(rend, (x + 5, y_off))
            y_off += 18

    def _draw_log_viewer(self, screen):
        """Draw scrollable battle log overlay."""
        bx, by = 150, 100
        bw, bh = 600, 500
        pygame.draw.rect(screen, BLACK, (bx, by, bw, bh))
        pygame.draw.rect(screen, GREEN_DIM, (bx, by, bw, bh), 2)

        title = self.game.fonts[16].render("战 斗 日 志", True, GREEN_BRIGHT)
        screen.blit(title, (bx + 10, by + 12))

        line_h = 18
        y = by + 45
        for msg in self.status_messages:
            if y > by + bh - 20:
                break
            rend = self.game.fonts[12].render(f"  {msg}", True, GREEN_DIM)
            screen.blit(rend, (bx + 10, y))
            y += line_h

        hint = self.game.fonts[12].render("按 L 或 Esc 关闭", True, GREEN_DARK)
        screen.blit(hint, (bx + bw - 140, by + bh - 22))

    def _draw_tutorial_overlay(self, screen):
        """Draw tutorial instruction overlay at the bottom-center."""
        if not self.tutorial_prompt:
            return
        lines = self.tutorial_prompt.split('\n')
        line_h = 22
        box_h = len(lines) * line_h + 20
        box_w = 700
        bx = (SCREEN_WIDTH - box_w) // 2
        by = SCREEN_HEIGHT - box_h - 50

        pygame.draw.rect(screen, BLACK, (bx, by, box_w, box_h))
        pygame.draw.rect(screen, GREEN_BRIGHT, (bx, by, box_w, box_h), 2)

        for i, line in enumerate(lines):
            rend = self.game.fonts[14].render(line, True, GREEN_BRIGHT)
            screen.blit(rend, (bx + 10, by + 10 + i * line_h))

    def _draw_alert(self, screen):
        """Draw alert message centered on screen."""
        mid_x = SCREEN_WIDTH // 2
        mid_y = SCREEN_HEIGHT // 2 - 50

        # Background box
        rend = self.game.fonts[24].render(self.alert_message, True, RED)
        r = rend.get_rect(center=(mid_x, mid_y))
        padding = 20
        bg_rect = pygame.Rect(r.left - padding, r.top - padding,
                               r.width + padding * 2, r.height + padding * 2)
        pygame.draw.rect(screen, BLACK, bg_rect)
        pygame.draw.rect(screen, RED, bg_rect, 2)
        screen.blit(rend, r)
