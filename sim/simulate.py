"""One flight: truth model -> sensors -> EKF -> guidance -> brake."""
import numpy as np
import config as c
from world import Wind, Parafoil, Sensors
from ekf import EKF
from guidance import Guidance


def fly(seed, guided=True, gps_loss_alt=None, log=False):
    """gps_loss_alt: GPS stops working below this height (None = never)."""
    rng = np.random.default_rng(seed)
    r = c.RELEASE_RADIUS * np.sqrt(rng.uniform())
    a = rng.uniform(-np.pi, np.pi)
    plant = Parafoil(rng, (r * np.cos(a), r * np.sin(a)), rng.uniform(-np.pi, np.pi))
    wind, sensors, guide = Wind(rng), Sensors(rng), Guidance()
    # the canopy is already flying at release, so GPS velocity must not start at zero
    plant.vel = plant.va * np.array([np.cos(plant.psi), np.sin(plant.psi)]) + wind.mean
    ekf = EKF(plant.pos + rng.normal(0, 2.5, 2), sensors.baro(plant), sensors.mag(plant))

    rows, err_f, err_gps, k, w = [], [], [], 0, np.zeros(2)
    while plant.h > 0 and k < 10000:
        gyro = sensors.gyro(plant)
        ekf.predict(gyro, c.DT)
        if k % 2 == 0 and not (gps_loss_alt is not None and plant.h < gps_loss_alt):
            z = sensors.gps(plant)
            ekf.gps(z)
            if k > 100:
                err_gps.append(np.linalg.norm(z[:2] - plant.pos))
                err_f.append(np.linalg.norm(ekf.x[:2] - plant.pos))
        ekf.baro(sensors.baro(plant))
        ekf.mag(sensors.mag(plant))

        u = 0.0
        if guided:
            psi_cmd = guide.heading_command(ekf.x[:2], ekf.x[2], ekf.x[3], ekf.x[4:6], ekf.x[7])
            u = guide.brake(psi_cmd, ekf.x[3], gyro - ekf.x[6])
        w = wind.step(plant.h, c.DT)
        plant.step(u, w, c.DT)
        if log:
            rows.append([k * c.DT, plant.pos[0], plant.pos[1], plant.h, ekf.x[0], ekf.x[1],
                         w[0], w[1], ekf.x[4], ekf.x[5], plant.u,
                         ["HOMING", "LOITER", "FINAL"].index(guide.phase)])
        k += 1

    # ground-speed against the wind at touchdown shows whether we landed into wind
    into_wind = None
    if np.linalg.norm(wind.mean) > 1.0:
        hdg = np.array([np.cos(plant.psi), np.sin(plant.psi)])
        ang = np.degrees(np.arccos(np.clip(-hdg @ wind.mean / np.linalg.norm(wind.mean), -1, 1)))
        into_wind = float(ang)
    return {"miss": float(np.linalg.norm(plant.pos)), "landing": plant.pos.copy(),
            "time": k * c.DT, "wind": float(np.linalg.norm(wind.mean)), "heading_err": into_wind,
            "rmse_filter": float(np.sqrt(np.mean(np.square(err_f)))) if err_f else None,
            "rmse_gps": float(np.sqrt(np.mean(np.square(err_gps)))) if err_gps else None,
            "log": np.array(rows)}
