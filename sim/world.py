"""Truth model: parafoil motion, wind and sensors."""
import numpy as np
import config as c


def wrap(a):
    """Wrap an angle to [-pi, pi)."""
    return (a + np.pi) % (2 * np.pi) - np.pi


class Wind:
    """Mean wind with height shear (power law) plus random gusts (Ornstein-Uhlenbeck)."""
    def __init__(self, rng, speed_max=5.0, gust_sigma=0.8, gust_tau=5.0):
        speed = rng.uniform(0, speed_max)          # at 1000 m
        direction = rng.uniform(-np.pi, np.pi)
        self.mean = speed * np.array([np.cos(direction), np.sin(direction)])
        self.sigma, self.tau, self.rng = gust_sigma, gust_tau, rng
        self.gust = np.zeros(2)

    def step(self, h, dt):
        a = dt / self.tau
        self.gust += -a * self.gust + self.sigma * np.sqrt(2 * a) * self.rng.standard_normal(2)
        shear = (max(h, 10.0) / 1000.0) ** 0.14
        return self.mean * shear + self.gust


class Parafoil:
    """4-degree-of-freedom point model: north, east, height, heading (+ yaw rate lag).
    u in [-1, 1] is the asymmetric brake command (+ turns right)."""
    def __init__(self, rng, pos, psi, uncertain=True):
        k = 1.0 if uncertain else 0.0
        self.va = c.VA * (1 + k * rng.normal(0, 0.05))
        self.vz = c.VZ * (1 + k * rng.normal(0, 0.06))
        self.kturn = c.MAX_YAW_RATE * (1 + k * rng.normal(0, 0.10))
        self.bias = k * rng.normal(0, 0.04)        # canopy asymmetry
        self.pos = np.array(pos, float)
        self.h = c.RELEASE_ALT
        self.psi, self.r = psi, 0.0
        self.u = 0.0                               # actual brake position
        self.vel = np.zeros(2)

    def step(self, u, wind, dt):
        step = c.BRAKE_RATE * dt                   # winches move at a limited speed
        self.u += float(np.clip(np.clip(u, -1, 1) - self.u, -step, step))
        u = self.u
        self.r += dt / c.TAU_TURN * (self.kturn * np.clip(u + self.bias, -1, 1) - self.r)
        self.psi = wrap(self.psi + self.r * dt)
        self.vel = self.va * np.array([np.cos(self.psi), np.sin(self.psi)]) + wind
        self.pos = self.pos + self.vel * dt
        self.h -= self.vz * (1 + 0.4 * u * u) * dt   # turning sinks faster


class Sensors:
    """Noisy GPS (5 Hz), barometer, magnetometer and yaw gyro (10 Hz)."""
    def __init__(self, rng):
        self.rng = rng
        self.gyro_bias = rng.normal(0, np.radians(0.5))
        self.baro_bias = rng.normal(0, 2.0)
        self.mag_bias = rng.normal(0, np.radians(2.0))

    def gyro(self, p):
        return p.r + self.gyro_bias + self.rng.normal(0, np.radians(0.3))

    def gps(self, p):
        pos = p.pos + self.rng.normal(0, 2.5, 2)
        vel = p.vel + self.rng.normal(0, 0.15, 2)
        return np.array([pos[0], pos[1], vel[0], vel[1]])

    def baro(self, p):
        return p.h + self.baro_bias + self.rng.normal(0, 1.0)

    def mag(self, p):
        return wrap(p.psi + self.mag_bias + self.rng.normal(0, np.radians(3.0)))
