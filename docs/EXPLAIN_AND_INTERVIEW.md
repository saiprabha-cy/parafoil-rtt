# Understand it before you present it

## The loop in one line
True canopy + wind -> noisy sensors -> Kalman filter -> guidance picks a heading -> controller sets brake.

## Files to read, in order
config.py, world.py, ekf.py, guidance.py, simulate.py, montecarlo.py, fsm.c

## Questions you should be able to answer
**Why a Kalman filter?** It blends a motion prediction with noisy measurements, weighting each by its
uncertainty. Here position error fell from about 3.5 m (raw GPS) to about 1 m.
**What is the state?** North, east, height, heading, wind north, wind east, gyro bias, sink rate.
**Why "extended"?** The motion model uses cos and sin of heading, so it is linearised with a Jacobian.
**How is wind estimated without an airspeed sensor?** Ground velocity minus assumed airspeed along the
heading. It is only as good as the airspeed assumption.
**What are Q and R?** Trust in the model and in the sensors. Larger R means trust that sensor less.
**Why the Joseph form?** It keeps the covariance symmetric and positive despite rounding.
**Explain the guidance.** Aim upwind of the target by wind x time-to-ground. Fly there, circle to lose
height, then fly a final line into wind, with S-turns if too high.
**Why is a parafoil hard to control?** It cannot climb or slow much; you steer and choose when to turn.
**What fails?** GPS lost at 500 m gives about 127 m median, worse than R1. The 90th percentile is about 175 m.
The mean heading at touchdown is often 20 degrees or more off the wind.
**What is dead reckoning here?** Predicting position from heading, assumed airspeed and last wind estimate.
**Why Monte Carlo?** One flight proves little; wind, sensor errors and canopy differences vary.
**Delta-v check?** Vis-viva: 7669 m/s circular minus speed at apogee of the new ellipse = 102 m/s.
**Why is heating only an estimate?** Sutton-Graves gives stagnation convective heating only.
**Stress check?** Net section 3924/(30x4) = 33 MPa; pin pressure 4P/(pi d t) = 125 MPa; FEM peak 153 MPa at the hole.
**Why incompatible-mode elements?** Plain 8-node bricks are too stiff in bending (shear locking).
**What would you do next?** Small drone-drop test, identify real canopy turn rate and glide, add wind from
forecast, add a flare, then hardware-in-the-loop on the ESP32.
**Did you write this alone?** Answer truthfully. A good answer: "I used an AI assistant to build the first
version; I ran it, checked it, and changed X." Then make sure X exists.

## Do these four changes yourself (this is what makes it yours)
1. Change wind speed_max to 7 m/s in world.py, rerun, explain the result.
2. Change LOITER_R and H_FINAL in config.py and compare.
3. Add one fix from docs/fmea.csv marked "not yet coded" (baro vs GPS height check is easiest).
4. Add one test to test_fsm.c.
