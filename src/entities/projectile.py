"""Shell physics — trajectory calculation."""

import math
from config import (
    MUZZLE_VELOCITY_BASE, CHARGE_SPEED_MULTIPLIERS,
    GRAVITY, MAP_SIZE_M, MAP_LEFT, MAP_TOP,
    M_TO_PIXEL_X, M_TO_PIXEL_Y,
    HE_RADIUS_KILL, HE_RADIUS_DAMAGE,
    AP_RADIUS_KILL, AP_RADIUS_DAMAGE,
)


class Projectile:
    """Simulates a shell in flight.

    Uses the analytic (closed-form) solution for parabolic flight
    under constant gravity on flat terrain. The impact point is
    exact — the sub-stepped update is only for the visual trajectory.
    """

    def __init__(self, start_x_m, start_y_m, azimuth_deg, elevation_deg,
                 charge_num, ammo_type):
        self.start_x = start_x_m
        self.start_y = start_y_m
        self.azimuth = math.radians(azimuth_deg)
        self.elevation = math.radians(elevation_deg)
        self.charge_num = charge_num
        self.ammo_type = ammo_type

        speed_mult = CHARGE_SPEED_MULTIPLIERS.get(charge_num, 0.4)
        self.v0 = MUZZLE_VELOCITY_BASE * speed_mult

        # Velocity components (constant horizontal, gravity affects vertical)
        self.dx = self.v0 * math.cos(self.elevation) * math.sin(self.azimuth)
        self.dy = -self.v0 * math.cos(self.elevation) * math.cos(self.azimuth)

        # Position (z=0 at ground, no initial height offset)
        self.x_m = start_x_m
        self.y_m = start_y_m
        self.z_m = 0.0

        self.time = 0.0
        self.impacted = False
        self.impact_x = None
        self.impact_y = None

        # Exact impact using closed-form solution (z=0 at launch and ground)
        # t_impact = 2 · v₀ · sin(θ) / g
        vz = self.v0 * math.sin(self.elevation)
        self.exact_flight_time = 2 * vz / GRAVITY if vz > 0 else 0
        self.exact_impact_x = self.x_m + self.dx * self.exact_flight_time
        self.exact_impact_y = self.y_m + self.dy * self.exact_flight_time

    def update(self, dt):
        """Advance the shell by dt seconds (visual only)."""
        if self.impacted:
            return

        # Clamp dt so we don't overshoot the exact impact
        remaining = self.exact_flight_time - self.time
        if remaining <= 0:
            self.x_m = self.exact_impact_x
            self.y_m = self.exact_impact_y
            self.impact_x = self.exact_impact_x
            self.impact_y = self.exact_impact_y
            self.impacted = True
            return

        step = min(dt, remaining)

        # Semi-implicit Euler
        self.time += step
        self.dx = self.v0 * math.cos(self.elevation) * math.sin(self.azimuth)
        self.dy = -self.v0 * math.cos(self.elevation) * math.cos(self.azimuth)
        self.x_m += self.dx * step
        self.y_m += self.dy * step

        # z position using exact formula at current time
        vz = self.v0 * math.sin(self.elevation)
        self.z_m = vz * self.time - 0.5 * GRAVITY * self.time * self.time

        # Check bounds (visual only)
        if (self.x_m < 0 or self.x_m > MAP_SIZE_M or
                self.y_m < 0 or self.y_m > MAP_SIZE_M):
            self.impact_x = self.x_m
            self.impact_y = self.y_m
            self.impacted = True

    def get_screen_pos(self):
        """Get map-surface-local pixel position for the shell."""
        sx = self.x_m * M_TO_PIXEL_X
        sy = self.y_m * M_TO_PIXEL_Y
        return sx, sy

    def get_explosion_radius(self):
        """Get explosion radius in meters."""
        if self.ammo_type == "AP":
            return AP_RADIUS_KILL, AP_RADIUS_DAMAGE
        elif self.ammo_type == "ILLUM":
            return 0, 0  # no damage
        return HE_RADIUS_KILL, HE_RADIUS_DAMAGE

    def check_target_hit(self, target_x, target_y):
        """Check if a target at given position was hit."""
        if self.ammo_type == "ILLUM":
            return False, "miss"  # no damage
        ix = self.exact_impact_x if self.impacted else self.x_m
        iy = self.exact_impact_y if self.impacted else self.y_m
        if ix is None:
            return False, "miss"
        dist = math.hypot(ix - target_x, iy - target_y)
        kill_r, dmg_r = self.get_explosion_radius()

        if dist <= kill_r:
            return True, "kill"
        elif dist <= dmg_r:
            return True, "damage"
        return False, "miss"
