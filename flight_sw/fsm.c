#include "fsm.h"

#define GPS_TIMEOUT_S   2.0f
#define IMU_TIMEOUT_S   0.3f
#define CAPTURE_M      63.0f   /* 1.5 x loiter radius */
#define LEAVE_M       168.0f   /* 4 x loiter radius   */
#define H_FINAL_M      82.0f
#define H_FLARE_M       6.0f

void fsm_init(fsm_t *f)
{
    f->state = ST_STANDBY;
    f->gps_lost = false;
    f->imu_fault = false;
    f->still_time_s = 0.0f;
}

void fsm_step(fsm_t *f, const inputs_t *in, float dt)
{
    f->gps_lost = in->gps_age_s > GPS_TIMEOUT_S;
    f->imu_fault = in->imu_age_s > IMU_TIMEOUT_S;

    switch (f->state) {
    case ST_STANDBY:
        if (in->release_detected) f->state = ST_DEPLOYED;
        break;
    case ST_DEPLOYED:
        if (in->canopy_open) f->state = ST_HOMING;
        break;
    case ST_HOMING:
        if (in->height_m <= H_FINAL_M) f->state = ST_FINAL;
        else if (in->dist_entry_m < CAPTURE_M) f->state = ST_LOITER;
        break;
    case ST_LOITER:
        if (in->height_m <= H_FINAL_M ||
            (in->height_m <= H_FINAL_M + 25.0f && in->dist_entry_m < 1.6f * 42.0f))
            f->state = ST_FINAL;
        else if (in->dist_entry_m > LEAVE_M) f->state = ST_HOMING;
        break;
    case ST_FINAL:                      /* one-way: never leave final for loiter */
        if (in->height_m <= H_FLARE_M) f->state = ST_FLARE;
        break;
    case ST_FLARE:
        f->still_time_s = (in->sink_mps < 0.3f) ? f->still_time_s + dt : 0.0f;
        if (f->still_time_s >= 3.0f) f->state = ST_LANDED;
        break;
    case ST_LANDED:
        break;
    }
}

float fsm_brake_limit(const fsm_t *f)
{
    if (f->imu_fault) return 0.0f;      /* cannot damp turns safely */
    switch (f->state) {
    case ST_HOMING:
    case ST_LOITER: return f->gps_lost ? 0.4f : 0.8f;
    case ST_FINAL:  return 0.6f;
    case ST_FLARE:  return 1.0f;
    default:        return 0.0f;
    }
}

const char *fsm_name(state_t s)
{
    static const char *n[] = {"STANDBY","DEPLOYED","HOMING","LOITER","FINAL","FLARE","LANDED"};
    return n[s];
}
