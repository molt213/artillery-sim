"""射击图板 — Drawing board for plotting observer bearings and target locations."""

import pygame
import math
from config import *


class PlottingBoard:
    """Overlay tool for map — draw direction lines, measure, mark targets."""

    MODE_LINE = 0  # Draw direction line from a point
    MODE_MARK = 1  # Place a target marker
    MODE_MEASURE = 2  # Measure distance
    MODE_NONE = 3

    def __init__(self, game):
        self.game = game
        self.mode = PlottingBoard.MODE_NONE
        self.lines = []  # [{start_x, start_y, end_x, end_y, azimuth, distance, color}]
        self.markers = []  # [{x, y, label, color}]
        self.drawing = False
        self.drag_start = None
        self.drag_current = None
        self.drag_tag = ""
        self.selected_line = None
        self.edit_buffer = ""
        self.edit_mode = False  # keyboard editing azimuth
        self.status_message = "图板已就绪"

    def activate(self):
        self.mode = PlottingBoard.MODE_LINE
        self.status_message = "画线模式：点击地图起点，拖拽画方向线"

    def deactivate(self):
        self.mode = PlottingBoard.MODE_NONE
        self.drawing = False
        self.drag_start = None
        self.drag_current = None

    def handle_event(self, event):
        """Handle mouse events on the map area."""
        gs = self._get_gameplay()
        if not gs:
            return

        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos
            if event.button == 3:  # Right click — remove nearest line
                if self._is_on_map(mx, my):
                    x_m, y_m = gs.map_renderer.screen_to_world(mx, my)
                    nearest = self._find_nearest_line(x_m, y_m)
                    if nearest is not None:
                        removed = self.lines.pop(nearest)
                        tag = removed.get('tag', '')
                        self.status_message = f"已删除方向线{tag}"
                    else:
                        # Remove nearest marker
                        nearest_m = self._find_nearest_marker(x_m, y_m)
                        if nearest_m is not None:
                            self.markers.pop(nearest_m)
                            self.status_message = "已删除标记点"
                return

            if event.button == 1:  # Left click
                if self._is_on_map(mx, my):
                    x_m, y_m = gs.map_renderer.screen_to_world(mx, my)

                    if self.mode == PlottingBoard.MODE_LINE:
                        self.drawing = True
                        self.drag_start = (x_m, y_m)
                        self.drag_current = (x_m, y_m)
                        # Check if starting near an observer
                        tag = self._find_observer_name(gs, x_m, y_m)
                        self.drag_tag = tag
                        if tag:
                            self.status_message = f"从 {tag} 画方向线，拖拽确认"
                        else:
                            self.status_message = "拖拽画方向线，松开确认"

                    elif self.mode == PlottingBoard.MODE_MARK:
                        self.markers.append({
                            "x": x_m, "y": y_m,
                            "label": f"目标{len(self.markers) + 1}",
                            "color": GREEN_BRIGHT
                        })
                        self.status_message = f"已标记目标{len(self.markers)}"

                    elif self.mode == PlottingBoard.MODE_MEASURE:
                        self.drawing = True
                        self.drag_start = (x_m, y_m)
                        self.drag_current = (x_m, y_m)
                        self.status_message = "拖拽测距"

        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1 and self.drawing:
                mx, my = event.pos
                if self._is_on_map(mx, my):
                    x_m, y_m = gs.map_renderer.screen_to_world(mx, my)
                    if self.mode == PlottingBoard.MODE_LINE and self.drag_start:
                        sx, sy = self.drag_start
                        dx = x_m - sx
                        dy = y_m - sy
                        dist = math.hypot(dx, dy)
                        az = (math.degrees(math.atan2(dx, -dy)) + 360) % 360
                        line = {
                            "start_x": sx, "start_y": sy,
                            "end_x": x_m, "end_y": y_m,
                            "azimuth": az, "distance": dist,
                            "color": GREEN_BRIGHT,
                        }
                        if hasattr(self, 'drag_tag') and self.drag_tag:
                            line['tag'] = self.drag_tag
                            line['color'] = GREEN  # tagged lines in brighter green
                        self.lines.append(line)
                        self.drag_tag = ""
                        self.status_message = f"方向线: 方位角 {az:.1f}°  距离 {dist:.0f}m"
                    elif self.mode == PlottingBoard.MODE_MEASURE and self.drag_start:
                        sx, sy = self.drag_start
                        dist = math.hypot(x_m - sx, y_m - sy)
                        self.status_message = f"距离: {dist:.0f}m"
                        # Draw a temporary measure line
                        self.lines.append({
                            "start_x": sx, "start_y": sy,
                            "end_x": x_m, "end_y": y_m,
                            "azimuth": 0, "distance": dist,
                            "color": GREEN_DARK,
                        })

                self.drawing = False
                self.drag_start = None
                self.drag_current = None

        elif event.type == pygame.MOUSEMOTION:
            if self.drawing and self.drag_start and self._is_on_map(event.pos[0], event.pos[1]):
                mx, my = event.pos
                x_m, y_m = gs.map_renderer.screen_to_world(mx, my)
                self.drag_current = (x_m, y_m)

        elif event.type == pygame.KEYDOWN:
            if self.edit_mode:
                if event.key == pygame.K_RETURN:
                    self._apply_edit()
                elif event.key == pygame.K_BACKSPACE:
                    self.edit_buffer = self.edit_buffer[:-1]
                elif event.key == pygame.K_ESCAPE:
                    self.edit_mode = False
                    self.edit_buffer = ""
                elif event.unicode.isdigit() or event.unicode == '.':
                    self.edit_buffer += event.unicode
            else:
                if event.key == pygame.K_d and self.mode != PlottingBoard.MODE_LINE:
                    self.mode = PlottingBoard.MODE_LINE
                    self.status_message = "画线模式"
                elif event.key == pygame.K_m:
                    self.mode = PlottingBoard.MODE_MARK
                    self.status_message = "标记模式：点击地图放置目标标记"
                elif event.key == pygame.K_r:
                    self.mode = PlottingBoard.MODE_MEASURE
                    self.status_message = "测距模式：拖拽测量距离"
                elif event.key == pygame.K_c:
                    self.lines.clear()
                    self.markers.clear()
                    self.status_message = "已清除所有标注"
                elif event.key == pygame.K_e and self.lines:
                    # Edit last line's azimuth
                    self.edit_mode = True
                    last = self.lines[-1]
                    self.edit_buffer = f"{last['azimuth']:.1f}"
                    self.status_message = f"编辑方位角: {self.edit_buffer}"

    def _apply_edit(self):
        """Apply keyboard edit to the last line's azimuth."""
        if not self.edit_buffer or not self.lines:
            return
        try:
            new_az = float(self.edit_buffer) % 360
            last = self.lines[-1]
            # Recalculate end point based on new azimuth, keeping distance
            dist = last['distance']
            rad = math.radians(new_az)
            dx = dist * math.sin(rad)
            dy = -dist * math.cos(rad)
            last['end_x'] = last['start_x'] + dx
            last['end_y'] = last['start_y'] + dy
            last['azimuth'] = new_az
            self.status_message = f"方位角已修正为 {new_az:.1f}°"
        except ValueError:
            self.status_message = "无效数值"
        self.edit_mode = False
        self.edit_buffer = ""

    def _is_on_map(self, x, y):
        return (MAP_LEFT <= x <= MAP_LEFT + MAP_WIDTH and
                MAP_TOP <= y <= MAP_TOP + MAP_HEIGHT)

    def _get_gameplay(self):
        """Get the active gameplay state."""
        if not self.game.states:
            return None
        top = self.game.states[-1]
        if hasattr(top, 'map_renderer'):
            return top
        return None

    def draw_overlay(self, surf):
        """Draw lines, markers, and drag preview onto the map surface."""
        # Draw completed lines
        for line in self.lines:
            sx = line['start_x'] * M_TO_PIXEL_X
            sy = line['start_y'] * M_TO_PIXEL_Y
            ex = line['end_x'] * M_TO_PIXEL_X
            ey = line['end_y'] * M_TO_PIXEL_Y
            color = line.get('color', GREEN_BRIGHT)
            pygame.draw.line(surf, color, (sx, sy), (ex, ey), 1)

            # Draw tag if available
            tag = line.get('tag', '')
            if tag:
                rend = self.game.fonts[12].render(tag, True, color)
                surf.blit(rend, (sx + 4, sy - 14))

            # Draw azimuth and distance label at midpoint
            if line['azimuth'] > 0:
                mid_x = (sx + ex) / 2
                mid_y = (sy + ey) / 2
                dist_str = f"  {line['distance']:.0f}m" if line['distance'] > 0 else ""
                label = f"{line['azimuth']:.0f}°{dist_str}"
                if tag:
                    label += f" / {tag}"
                rend = self.game.fonts[12].render(label, True, color)
                surf.blit(rend, (mid_x + 4, mid_y - 8))

        # Draw drag preview
        if self.drawing and self.drag_start and self.drag_current:
            sx = self.drag_start[0] * M_TO_PIXEL_X
            sy = self.drag_start[1] * M_TO_PIXEL_Y
            ex = self.drag_current[0] * M_TO_PIXEL_X
            ey = self.drag_current[1] * M_TO_PIXEL_Y

            if self.mode == PlottingBoard.MODE_LINE:
                pygame.draw.line(surf, GREEN, (sx, sy), (ex, ey), 1)
                # Show live azimuth and distance
                dx = self.drag_current[0] - self.drag_start[0]
                dy = self.drag_current[1] - self.drag_start[1]
                dist = math.hypot(dx, dy)
                az = (math.degrees(math.atan2(dx, -dy)) + 360) % 360
                label = f"A:{az:.0f}° D:{dist:.0f}m"
                rend = self.game.fonts[12].render(label, True, GREEN_BRIGHT)
                surf.blit(rend, (int((sx + ex) / 2) + 4, int((sy + ey) / 2) - 12))
            elif self.mode == PlottingBoard.MODE_MEASURE:
                pygame.draw.line(surf, GREEN_DARK, (sx, sy), (ex, ey), 1)

        # Draw markers
        for marker in self.markers:
            lx = marker['x'] * M_TO_PIXEL_X
            ly = marker['y'] * M_TO_PIXEL_Y
            color = marker.get('color', GREEN_BRIGHT)
            # Cross
            s = 6
            pygame.draw.line(surf, color, (lx - s, ly), (lx + s, ly), 1)
            pygame.draw.line(surf, color, (lx, ly - s), (lx, ly + s), 1)
            # Circle
            pygame.draw.circle(surf, color, (int(lx), int(ly)), s, 1)
            # Label
            label = self.game.fonts[12].render(marker['label'], True, color)
            surf.blit(label, (lx + 8, ly - 4))

    def get_status(self):
        """Return status text for the status bar."""
        if self.edit_mode:
            return f"编辑方位角: {self.edit_buffer}_"
        return self.status_message

    def get_last_marker(self):
        """Get the most recently placed marker coordinates."""
        if self.markers:
            m = self.markers[-1]
            return m['x'], m['y']
        return None

    def _find_observer_name(self, gs, x_m, y_m):
        """Find observer near the given position."""
        mission = gs.mission
        for obs in mission.get('observers', []):
            ox, oy = obs['x_m'], obs['y_m']
            dist = math.hypot(x_m - ox, y_m - oy)
            if dist < 300:  # 300 meters proximity
                return obs['name']
        return ""

    def _find_nearest_line(self, x_m, y_m):
        """Find index of line nearest to given position (within threshold)."""
        threshold = 200  # meters
        nearest_idx = None
        nearest_dist = threshold
        for i, line in enumerate(self.lines):
            # Distance from point to line segment
            dist = self._point_to_line_dist(
                x_m, y_m,
                line['start_x'], line['start_y'],
                line['end_x'], line['end_y']
            )
            if dist < nearest_dist:
                nearest_dist = dist
                nearest_idx = i
        return nearest_idx

    def _find_nearest_marker(self, x_m, y_m):
        """Find index of marker nearest to given position."""
        threshold = 200
        nearest_idx = None
        nearest_dist = threshold
        for i, m in enumerate(self.markers):
            dist = math.hypot(x_m - m['x'], y_m - m['y'])
            if dist < nearest_dist:
                nearest_dist = dist
                nearest_idx = i
        return nearest_idx

    def _point_to_line_dist(self, px, py, x1, y1, x2, y2):
        """Distance from point (px, py) to line segment (x1,y1)-(x2,y2)."""
        dx = x2 - x1
        dy = y2 - y1
        if dx == 0 and dy == 0:
            return math.hypot(px - x1, py - y1)
        t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
        t = max(0, min(1, t))
        nx = x1 + t * dx
        ny = y1 + t * dy
        return math.hypot(px - nx, py - ny)
