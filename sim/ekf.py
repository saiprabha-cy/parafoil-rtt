"""Extended Kalman filter.
State x = [north, east, height, heading, wind_north, wind_east, gyro_bias, sink_rate]."""
import numpy as np
import config as c
from world import wrap


class EKF:
    def __init__(self, pos, h, psi):
        self.x = np.array([pos[0], pos[1], h, psi, 0.0, 0.0, 0.0, c.VZ])
        self.P = np.diag([25, 25, 9, 0.1, 9, 9, 0.001, 0.25]).astype(float)
        self.Q = np.diag([0.5, 0.5, 0.3, 0.001, 0.05, 0.05, 1e-7, 0.002]) * c.DT

    def predict(self, gyro, dt):
        pn, pe, h, psi, wn, we, bg, vz = self.x
        self.x = np.array([pn + (c.VA * np.cos(psi) + wn) * dt,
                           pe + (c.VA * np.sin(psi) + we) * dt,
                           h - vz * dt,
                           wrap(psi + (gyro - bg) * dt),
                           wn, we, bg, vz])
        F = np.eye(8)                       # Jacobian of the motion model
        F[0, 3], F[0, 4] = -c.VA * np.sin(psi) * dt, dt
        F[1, 3], F[1, 5] = c.VA * np.cos(psi) * dt, dt
        F[3, 6] = -dt
        F[2, 7] = -dt
        self.P = F @ self.P @ F.T + self.Q

    def _update(self, innov, H, R):
        S = H @ self.P @ H.T + R
        K = np.linalg.solve(S, H @ self.P).T
        self.x = self.x + K @ innov
        self.x[3] = wrap(self.x[3])
        I_KH = np.eye(8) - K @ H
        self.P = I_KH @ self.P @ I_KH.T + K @ R @ K.T    # Joseph form, stays symmetric

    def gps(self, z):
        psi, wn, we = self.x[3], self.x[4], self.x[5]
        pred = np.array([self.x[0], self.x[1], c.VA * np.cos(psi) + wn, c.VA * np.sin(psi) + we])
        H = np.zeros((4, 8))
        H[0, 0] = H[1, 1] = 1
        H[2, 3], H[2, 4] = -c.VA * np.sin(psi), 1
        H[3, 3], H[3, 5] = c.VA * np.cos(psi), 1
        self._update(z - pred, H, np.diag([6.25, 6.25, 0.25, 0.25]))

    def baro(self, z):
        H = np.zeros((1, 8)); H[0, 2] = 1
        self._update(np.array([z - self.x[2]]), H, np.array([[5.0]]))

    def mag(self, z):
        H = np.zeros((1, 8)); H[0, 3] = 1
        self._update(np.array([wrap(z - self.x[3])]), H, np.array([[np.radians(4.0) ** 2]]))
