#ifndef FSM_H
#define FSM_H
#include <stdbool.h>

typedef enum { ST_STANDBY, ST_DEPLOYED, ST_HOMING, ST_LOITER, ST_FINAL, ST_FLARE, ST_LANDED } state_t;

typedef struct {
    float height_m;          /* above target, from EKF                 */
    float dist_entry_m;      /* distance to final-approach entry point */
    float sink_mps;          /* positive downwards                     */
    bool  release_detected;  /* breakwire                              */
    bool  canopy_open;       /* deceleration / sink-rate check         */
    float gps_age_s;         /* time since last good fix               */
    float imu_age_s;         /* time since last good IMU sample        */
} inputs_t;

typedef struct {
    state_t state;
    bool gps_lost;           /* fault flag: navigate by dead reckoning */
    bool imu_fault;          /* fault flag: neutral brakes             */
    float still_time_s;
} fsm_t;

void  fsm_init(fsm_t *f);
void  fsm_step(fsm_t *f, const inputs_t *in, float dt);
float fsm_brake_limit(const fsm_t *f);   /* allowed |brake command| 0..1 */
const char *fsm_name(state_t s);
#endif
