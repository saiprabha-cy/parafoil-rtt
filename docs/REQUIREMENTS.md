# Requirements (our own design targets, not from any company)
| ID | Requirement | Verified by |
|---|---|---|
| R1 | Median miss < 100 m, 1 km release within 800 m of target, wind up to 5 m/s | Monte Carlo |
| R2 | 90th percentile miss < 200 m in the same conditions | Monte Carlo |
| R3 | Median miss < 150 m if GPS is lost below 200 m | Monte Carlo |
| R4 | Filter position error lower than raw GPS error | Monte Carlo |

History to state honestly: R1 was set before coding. R2 to R4 were set during development,
after early results had been seen. Guidance gains were tuned on seeds 1000-1059 and the
reported results use seeds 0-499. A start-up bug (zero GPS velocity at release) was found
by reading the plots and fixed, and a winch speed limit was added, before the final run.

## Limits of the study
- Parafoil is a point model with a turn lag; no pendulum motion, flare or opening dynamics.
- Canopy coefficients are assumed. The CL/CD model matches the simulator by choice of assumptions; that is not validation.
- The brake command often sits at its limit and reverses quickly; real winches and lines need a smoother law.
- Wind up to 5 m/s with simple gusts. Stronger wind will do worse.
- Release starts at 1 km near the target. Entry dispersion over about 3000 km downrange is NOT modelled;
  a real system must control entry far better or open the canopy much higher.
- Entry uses a round, non-rotating Earth, no lift, constant drag coefficient.
- The lug carries the full 8 g load with an assumed cosine pin pressure; no fatigue, no contact.
