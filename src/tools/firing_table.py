"""射表 — 66式152mm加榴炮射击诸元表

根据游戏内物理参数生成，与弹道模拟完全对应。
每个射距包含低射界(<45°)和高射界(>45°)两个解。
角度单位: 度 (°)  1密位 = 0.06°
"""

import math
from config import MUZZLE_VELOCITY_BASE, CHARGE_SPEED_MULTIPLIERS, GRAVITY


class FiringTable:
    """Firing table with low-angle and high-angle solutions."""

    def __init__(self):
        self.table = {}  # {charge: [(range_m, low_el, high_el, flight_time_low, flight_time_high)]}
        self._generate()

    def _generate(self):
        """Generate full firing data for all charges (100m steps)."""
        for charge in range(1, 6):
            v0 = MUZZLE_VELOCITY_BASE * CHARGE_SPEED_MULTIPLIERS[charge]
            v0sq = v0 * v0
            max_range = v0sq / GRAVITY

            entries = []
            step = 100
            start = 200

            for rng in range(start, int(max_range) + step, step):
                if rng > max_range:
                    rng = int(max_range)
                if rng < start:
                    continue

                sin_2theta = rng * GRAVITY / v0sq
                sin_2theta = max(-1, min(1, sin_2theta))

                # Low-angle solution (<= 45 deg)
                theta_low = math.degrees(0.5 * math.asin(sin_2theta))

                # High-angle solution (>= 45 deg)
                theta_high = 90.0 - theta_low

                # Flight time
                vz_low = v0 * math.sin(math.radians(theta_low))
                t_low = 2 * vz_low / GRAVITY if vz_low > 0 else 0
                vz_high = v0 * math.sin(math.radians(theta_high))
                t_high = 2 * vz_high / GRAVITY if vz_high > 0 else 0

                entries.append((rng, round(theta_low, 1), round(theta_high, 1),
                                round(t_low, 1), round(t_high, 1)))

                if rng >= max_range:
                    break

            self.table[charge] = entries

    def lookup(self, charge, range_m, high_angle=False):
        """Look up elevation for (charge, range). Returns (el_deg, flight_time, valid)."""
        if charge not in self.table or not self.table[charge]:
            return 0, 0, False

        max_r = self.table[charge][-1][0]
        if range_m > max_r or range_m < 200:
            return 0, 0, False

        entries = self.table[charge]
        for i in range(len(entries) - 1):
            r1, lo1, hi1, tl1, th1 = entries[i]
            r2, lo2, hi2, tl2, th2 = entries[i + 1]
            if r1 <= range_m <= r2:
                if r2 == r1:
                    frac = 0
                else:
                    frac = (range_m - r1) / (r2 - r1)
                if high_angle:
                    el = hi1 + frac * (hi2 - hi1)
                    t = th1 + frac * (th2 - th1)
                else:
                    el = lo1 + frac * (lo2 - lo1)
                    t = tl1 + frac * (tl2 - tl1)
                return round(el, 1), round(t, 1), True

        r, lo, hi, tl, th = entries[-1]
        return (hi if high_angle else lo), (th if high_angle else tl), True

    def get_max_range(self, charge):
        if charge in self.table and self.table[charge]:
            return self.table[charge][-1][0]
        return 0

    def get_table_lines(self):
        """Get formatted display lines."""
        lines = []

        lines.append(("header", "        66式152mm加榴炮 射表"))
        lines.append(("blank", ""))
        lines.append(("note", " 低射界(<45°) / 高射界(>45°)    ↑↓翻页 Esc关闭"))
        lines.append(("blank", ""))

        for charge in range(1, 6):
            v0 = MUZZLE_VELOCITY_BASE * CHARGE_SPEED_MULTIPLIERS[charge]
            max_r = self.get_max_range(charge)
            lines.append(("charge_hdr",
                f" ── {charge}号发射药  (初速{v0:.0f}m/s  最大射程{max_r}m) ──"))

            col_hdr = "  距离(m)  │  低射界(°) │  高射界(°) │  飞行时间(低/高)"
            lines.append(("col_hdr", col_hdr))
            lines.append(("divider", ""))

            for rng, lo, hi, tl, th in self.table[charge]:
                row = f"  {rng:5d}    │   {lo:5.1f}°   │   {hi:5.1f}°   │  {tl:4.1f}s / {th:4.1f}s"
                lines.append(("data", row))

            lines.append(("blank", ""))

        lines.append(("note", " 角度单位: 度(°)  1密位≈0.06°"))
        return lines
