"""Terrain generation — heightmap and contour extraction."""

import math
import random
from config import MAP_SIZE_M, CONTOUR_INTERVAL, HEIGHT_MAX


class Terrain:
    """Generates and stores terrain height data."""

    def __init__(self, seed=None):
        if seed is not None:
            random.seed(seed)
        self.resolution = 200  # samples per axis
        self.heights = self._generate_heightmap()
        self.contours = self._extract_contours()

    def _generate_heightmap(self):
        """Generate heightmap using Gaussian hills."""
        nx, ny = self.resolution, self.resolution
        heights = [[0.0 for _ in range(ny)] for _ in range(nx)]

        # Generate random hill features — lower heights to avoid stacking
        features = []
        num_features = random.randint(8, 14)
        for _ in range(num_features):
            cx = random.uniform(0.15, 0.85)
            cy = random.uniform(0.15, 0.85)
            sigma = random.uniform(0.08, 0.18)
            height = random.uniform(40, 120)
            features.append((cx, cy, sigma, height))

        # Ridge lines
        num_ridges = random.randint(1, 3)
        for _ in range(num_ridges):
            x1 = random.uniform(0.1, 0.9)
            y1 = random.uniform(0.1, 0.9)
            x2 = random.uniform(0.1, 0.9)
            y2 = random.uniform(0.1, 0.9)
            ridge_height = random.uniform(30, 80)
            ridge_width = random.uniform(0.04, 0.1)
            features.append(("ridge", x1, y1, x2, y2, ridge_height, ridge_width))

        # Compute heights
        max_h = 0.0
        for ix in range(nx):
            for iy in range(ny):
                x = ix / nx
                y = iy / ny

                # Distance-based falloff from edges (valleys at edges)
                edge_factor = math.sin(x * math.pi) * math.sin(y * math.pi)
                edge_factor = max(0, edge_factor)

                h = 0.0
                for feat in features:
                    if feat[0] == "ridge":
                        _, x1, y1, x2, y2, rh, rw = feat
                        dx = x2 - x1
                        dy = y2 - y1
                        length = math.hypot(dx, dy)
                        if length == 0:
                            continue
                        t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (length * length)))
                        px = x1 + t * dx
                        py = y1 + t * dy
                        dist = math.hypot(x - px, y - py)
                        h += rh * math.exp(-(dist * dist) / (2 * rw * rw))
                    else:
                        cx, cy, sigma, height = feat
                        dx = x - cx
                        dy = y - cy
                        dist2 = dx * dx + dy * dy
                        h += height * math.exp(-dist2 / (2 * sigma * sigma))

                # Apply edge factor to make edges flat
                h *= edge_factor

                # Gentle base slope from NW to SE
                h += 5 + 8 * math.sin(x * math.pi * 0.8) + 5 * math.cos(y * math.pi * 0.6)

                heights[ix][iy] = h
                max_h = max(max_h, h)

        # Normalize so max height is HEIGHT_MAX (500)
        if max_h > 0:
            scale = HEIGHT_MAX / max_h
            for ix in range(nx):
                for iy in range(ny):
                    heights[ix][iy] = min(heights[ix][iy] * scale, HEIGHT_MAX)

        return heights

    def _extract_contours(self):
        """Extract contour polylines by scanning at a moderate resolution."""
        contours = []
        # Lower effective resolution for cleaner contours
        step = 4  # sample every 4th point
        n = self.resolution

        level = CONTOUR_INTERVAL
        while level < HEIGHT_MAX:
            pts = []
            # Scan horizontally: find where each row crosses the level
            for iy in range(0, n, step):
                row_pts = []
                for ix in range(0, n - 1, step):
                    h0 = self.heights[ix][iy]
                    h1 = self.heights[min(ix + step, n - 1)][iy]
                    if (h0 < level and h1 >= level) or (h0 >= level and h1 < level):
                        t = (level - h0) / (h1 - h0) if h1 != h0 else 0.5
                        x = (ix + t * step) / n
                        y = iy / n
                        row_pts.append((x, y))
                pts.extend(row_pts)

            # Scan vertically
            for ix in range(0, n, step):
                col_pts = []
                for iy in range(0, n - 1, step):
                    h0 = self.heights[ix][iy]
                    h1 = self.heights[ix][min(iy + step, n - 1)]
                    if (h0 < level and h1 >= level) or (h0 >= level and h1 < level):
                        t = (level - h0) / (h1 - h0) if h1 != h0 else 0.5
                        x = ix / n
                        y = (iy + t * step) / n
                        col_pts.append((x, y))
                pts.extend(col_pts)

            # Convert points to simple pairs (x1,y1,x2,y2) for rendering
            # Connect sorted nearby points to form polylines
            segments = self._connect_contour_points(pts)
            if segments:
                contours.append((level, segments))

            level += CONTOUR_INTERVAL

        return contours

    def _connect_contour_points(self, pts):
        """Convert scattered points into line segments by connecting nearby pairs."""
        if len(pts) < 2:
            return []

        # Simple approach: sort by x then y, connect consecutive close points
        pts = sorted(set(pts))
        segments = []
        i = 0
        while i < len(pts) - 1:
            p1 = pts[i]
            p2 = pts[i + 1]
            dx = p1[0] - p2[0]
            dy = p1[1] - p2[1]
            if math.hypot(dx, dy) < 0.05:  # threshold for connection
                segments.append((p1, p2))
                i += 2
            else:
                i += 1
        return segments

    def get_height_at(self, x_m, y_m):
        """Get terrain height at given map coordinates (meters)."""
        nx = self.resolution
        ix = int(x_m / MAP_SIZE_M * (nx - 1))
        iy = int(y_m / MAP_SIZE_M * (nx - 1))
        ix = max(0, min(nx - 1, ix))
        iy = max(0, min(nx - 1, iy))
        return self.heights[ix][iy]
