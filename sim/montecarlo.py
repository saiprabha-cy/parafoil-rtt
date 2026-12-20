"""Run 500 random flights per case, save CSV, plots and a PASS/FAIL table.
Usage:  python montecarlo.py [number_of_runs]"""
import csv, json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import config as c
from simulate import fly

OUT = Path(__file__).resolve().parent.parent / "results"
CASES = {"guided": {}, "gps_lost_below_500m": {"gps_loss_alt": 500}, "gps_lost_below_200m": {"gps_loss_alt": 200},
         "unguided": {"guided": False}}


def one(args):
    seed, kw = args
    r = fly(seed, **kw)
    r.pop("log")
    return r


def main(n=500):
    OUT.mkdir(exist_ok=True)
    summary, miss = {}, {}
    with Pool() as pool:
        for name, kw in CASES.items():
            res = pool.map(one, [(s, kw) for s in range(n)])
            m = miss[name] = np.array([r["miss"] for r in res])
            he = [r["heading_err"] for r in res if r["heading_err"] is not None]
            summary[name] = {"runs": n, "median_m": float(np.median(m)), "p90_m": float(np.percentile(m, 90)),
                             "max_m": float(m.max()), "within_100m_pct": float(100 * np.mean(m < 100)),
                             "median_heading_error_from_upwind_deg": float(np.median(he)),
                             "into_wind_within_45deg_pct": float(100 * np.mean(np.array(he) < 45)),
                             "ekf_rmse_m": float(np.mean([r["rmse_filter"] for r in res if r["rmse_filter"]])),
                             "gps_rmse_m": float(np.mean([r["rmse_gps"] for r in res if r["rmse_gps"]]))}
            with open(OUT / f"mc_{name}.csv", "w", newline="") as f:
                w = csv.writer(f); w.writerow(["seed", "miss_m", "north_m", "east_m", "time_s", "wind_mps"])
                for s, r in enumerate(res):
                    w.writerow([s, round(r["miss"], 2), *np.round(r["landing"], 2), round(r["time"], 1), round(r["wind"], 2)])
            if name != "unguided":
                fig, ax = plt.subplots(figsize=(6, 6))
                p = np.array([r["landing"] for r in res])
                ax.scatter(p[:, 1], p[:, 0], s=8, alpha=0.5)
                ax.add_patch(plt.Circle((0, 0), 100, fill=False, color="red", label="100 m requirement"))
                ax.plot(0, 0, "r+", ms=14)
                lim = max(250, np.percentile(np.abs(p), 99))
                ax.set(xlim=(-lim, lim), ylim=(-lim, lim), xlabel="East (m)", ylabel="North (m)",
                       title=f"Landing points, {name} ({n} runs)", aspect="equal")
                ax.legend(); ax.grid(alpha=0.3); fig.tight_layout()
                fig.savefig(OUT / f"scatter_{name}.png", dpi=150); plt.close(fig)
            print(name, {k: round(v, 1) for k, v in summary[name].items()})

    fig, ax = plt.subplots(figsize=(8, 5))
    for name, m in miss.items():
        ax.plot(np.sort(m), np.arange(1, n + 1) / n, label=name)
    ax.axvline(100, color="red", ls="--"); ax.set(xscale="log", xlabel="Miss distance (m)", ylabel="Fraction of runs")
    ax.legend(); ax.grid(alpha=0.3); fig.tight_layout(); fig.savefig(OUT / "miss_cdf.png", dpi=150); plt.close(fig)

    g = summary["guided"]
    verdict = {"R1 median miss < 100 m (nominal)": bool(g["median_m"] < 100),
               "R2 90th percentile < 200 m (nominal)": bool(g["p90_m"] < 200),
               "R3 median miss < 150 m with GPS lost below 200 m": bool(summary["gps_lost_below_200m"]["median_m"] < 150),
               "R4 EKF position error below raw GPS error": bool(g["ekf_rmse_m"] < g["gps_rmse_m"])}
    json.dump({"summary": summary, "requirements": verdict}, open(OUT / "summary.json", "w"), indent=2)
    for k, v in verdict.items():
        print("PASS" if v else "FAIL", k)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 500)
