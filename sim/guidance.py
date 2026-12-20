"""Three-phase guidance: HOMING -> LOITER (lose height) -> FINAL (land into wind).

Idea: work in the air mass. If the canopy lands after T = h / sink seconds, the wind
will carry it W*T. So aim at (target - W*T) and the drift takes care of itself."""
import numpy as np
import config as c
from world import wrap

HOMING, LOITER, FINAL = "HOMING", "LOITER", "FINAL"


class Guidance:
    def __init__(self, target=(0.0, 0.0)):
        self.target = np.array(target, float)
        self.phase = HOMING
        self.upwind = 0.0

    def heading_command(self, pos, h, psi, wind, vz=c.VZ):
        vz = float(np.clip(vz, 0.8 * c.VZ, 1.3 * c.VZ))
        t_go = max(h, 0.0) / vz
        # wind weakens near the ground; use an average over the remaining height
        aim = self.target - c.WIND_FACTOR * wind * t_go
        if np.linalg.norm(wind) > 0.5:
            self.upwind = np.arctan2(-wind[1], -wind[0])
        u = np.array([np.cos(self.upwind), np.sin(self.upwind)])

        # final-approach entry point, downwind of the aim point
        t_final = c.H_FINAL / vz
        entry = self.target - c.WIND_FACTOR * wind * t_go - c.VA * t_final * u * c.ENTRY_FACTOR

        d = entry - pos
        dist = np.linalg.norm(d)
        if self.phase == HOMING and dist < 1.5 * c.LOITER_R:
            self.phase = LOITER
        if self.phase == LOITER and dist > 4 * c.LOITER_R:
            self.phase = HOMING
        if self.phase != FINAL and h <= c.H_FINAL + 25:
            # turn in when the canopy is near the entry point, or when height runs out
            if dist < 1.6 * c.LOITER_R or h <= c.H_FINAL:
                self.phase = FINAL

        if self.phase == HOMING:
            return np.arctan2(d[1], d[0])
        if self.phase == LOITER:
            # circle the entry point: tangent heading plus radial correction
            radial = np.arctan2(pos[1] - entry[1], pos[0] - entry[0])
            return wrap(radial + np.pi / 2 + np.arctan((dist * -1 + c.LOITER_R) / -30.0))
        # FINAL: fly the line through the aim point, pointing upwind
        rel = pos - aim
        along = rel @ u
        cross = u[0] * rel[1] - u[1] * rel[0]
        line = wrap(self.upwind + np.arctan(-cross / c.LINE_GAIN))
        excess = c.VA * t_go - (-along)          # path left minus distance still to fly
        if excess > c.S_TURN and h > 30:                # too high: S-turn to burn height
            side = 1.0 if cross <= 0 else -1.0
            return wrap(self.upwind + side * np.radians(min(100, excess)))
        if along > c.OVERSHOOT and h > 35:                 # overshot: come back
            return np.arctan2(-rel[1], -rel[0])
        return line

    def brake(self, psi_cmd, psi, yaw_rate):
        u = c.KP * wrap(psi_cmd - psi) - c.KD * yaw_rate
        limit = 0.6 if self.phase == FINAL else 0.8
        return float(np.clip(u, -limit, limit))
