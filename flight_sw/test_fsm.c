#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "fsm.h"

/* Floats are compared with a tolerance: a 32-bit x87 build can give exact == the wrong answer. */
#define NEAR(a, b) (fabsf((float)(a) - (float)(b)) < 1e-6f)

static inputs_t base(void)
{
    inputs_t in = {1000.0f, 500.0f, 3.8f, false, false, 0.1f, 0.01f};
    return in;
}

int main(void)
{
    fsm_t f;
    inputs_t in = base();

    fsm_init(&f);                                   /* 1: waits for release */
    fsm_step(&f, &in, 0.1f);  assert(f.state == ST_STANDBY);
    assert(NEAR(fsm_brake_limit(&f), 0.0f));

    in.release_detected = true;  fsm_step(&f, &in, 0.1f); assert(f.state == ST_DEPLOYED);
    fsm_step(&f, &in, 0.1f);     assert(f.state == ST_DEPLOYED);   /* 2: canopy not yet open */
    in.canopy_open = true;       fsm_step(&f, &in, 0.1f); assert(f.state == ST_HOMING);

    in.gps_age_s = 5.0f;         fsm_step(&f, &in, 0.1f);          /* 3: GPS loss */
    assert(f.gps_lost && NEAR(fsm_brake_limit(&f), 0.4f));
    in.gps_age_s = 0.1f;         fsm_step(&f, &in, 0.1f); assert(!f.gps_lost);

    in.imu_age_s = 1.0f;         fsm_step(&f, &in, 0.1f);          /* 4: IMU fault */
    assert(f.imu_fault && NEAR(fsm_brake_limit(&f), 0.0f));
    in.imu_age_s = 0.01f;

    in.dist_entry_m = 40.0f;     fsm_step(&f, &in, 0.1f); assert(f.state == ST_LOITER);
    in.dist_entry_m = 300.0f;    fsm_step(&f, &in, 0.1f); assert(f.state == ST_HOMING);
    in.height_m = 80.0f;         fsm_step(&f, &in, 0.1f); assert(f.state == ST_FINAL);
    in.dist_entry_m = 500.0f; in.height_m = 70.0f;
    fsm_step(&f, &in, 0.1f);     assert(f.state == ST_FINAL);      /* 5: no going back */
    in.height_m = 5.0f;          fsm_step(&f, &in, 0.1f); assert(f.state == ST_FLARE);
    in.sink_mps = 0.0f;
    for (int i = 0; i < 40; i++) fsm_step(&f, &in, 0.1f);
    assert(f.state == ST_LANDED && NEAR(fsm_brake_limit(&f), 0.0f));

    puts("All state-machine tests passed.");
    return 0;
}
