
#include "residual_generators.h"

#include <limits.h>

/*
 * Sensor measurement indices:
 *
 * y1: Pressure in tank 1
 * y2: Flow between tank 2 and tank 3
 * y3: Inlet flow
 */

enum { SENSOR_P1 = 0, SENSOR_Q2 = 1, SENSOR_Q0 = 2 };

/* Integral causality - float64 */

double int_f64(const double z[3], State_f64 *s, const Params_f64 *p,
               double Ts) {
  double p1 = s->p1;
  double p2 = s->p2;

  /* Flow between tank 1 and tank 2 */
  double q1 = (p1 - p2) / p->Rv1;

  /* Tank dynamics */
  double dp1 = (z[SENSOR_Q0] - q1) / p->CT1;
  double dp2 = (q1 - z[SENSOR_Q2]) / p->CT2;

  /* Compare estimated and measured pressure */
  double residual = p1 - z[SENSOR_P1];

  /* Explicit Euler integration */
  s->p1 = p1 + Ts * dp1;
  s->p2 = p2 + Ts * dp2;

  return residual;
}

/* Derivative causality - float64 */

double diff_f64(const double z[3], State_f64 *s, const Params_f64 *p,
                double Ts) {
  double p1 = z[SENSOR_P1];

  /* Backward difference */
  double dp1 = (p1 - s->p1) / Ts;

  /* Reconstruct the internal flow */
  double q1 = -p->CT1 * dp1 + z[SENSOR_Q0];

  /* Reconstruct the pressure in tank 2 */
  double p2 = -p->Rv1 * q1 + p1;

  double dp2 = (p2 - s->p2) / Ts;

  /* Evaluate the mass balance of tank 2 */
  double residual = -dp2 + (q1 - z[SENSOR_Q2]) / p->CT2;

  /* Store pressures for the next sample */
  s->p1 = p1;
  s->p2 = p2;

  return residual;
}

/* Integral causality - float32 */

float int_f32(const float z[3], State_f32 *s, const Params_f32 *p, float Ts) {
  float p1 = s->p1;
  float p2 = s->p2;

  /* Flow between tank 1 and tank 2 */
  float q1 = (p1 - p2) / p->Rv1;

  /* Tank dynamics */
  float dp1 = (z[SENSOR_Q0] - q1) / p->CT1;
  float dp2 = (q1 - z[SENSOR_Q2]) / p->CT2;

  /* Compare estimated and measured pressure */
  float residual = p1 - z[SENSOR_P1];

  /* Explicit Euler integration */
  s->p1 = p1 + Ts * dp1;
  s->p2 = p2 + Ts * dp2;

  return residual;
}

/* Derivative causality - float32 */

float diff_f32(const float z[3], State_f32 *s, const Params_f32 *p, float Ts) {
  float p1 = z[SENSOR_P1];

  /* Backward difference */
  float dp1 = (p1 - s->p1) / Ts;

  /* Reconstruct the internal flow */
  float q1 = -p->CT1 * dp1 + z[SENSOR_Q0];

  /* Reconstruct the pressure in tank 2 */
  float p2 = -p->Rv1 * q1 + p1;

  float dp2 = (p2 - s->p2) / Ts;

  /* Evaluate the mass balance of tank 2 */
  float residual = -dp2 + (q1 - z[SENSOR_Q2]) / p->CT2;

  /* Store pressures for the next sample */
  s->p1 = p1;
  s->p2 = p2;

  return residual;
}

/*
 * Signed Q12.20 fixed-point arithmetic
 *
 * - 32-bit representation
 * - 20 fractional bits
 * - 64-bit intermediate results
 * - Rounding to nearest, ties away from zero
 * - Saturation in case of overflow
 *
 * Saturation and division-by-zero events are recorded
 * in the arithmetic fault counter.
 */

/* Limit a 64-bit intermediate to the signed 32-bit range */

static int32_t q20_saturate(int64_t value, State_q20 *s) {
  if (value > INT32_MAX) {
    s->faults++;
    return INT32_MAX;
  }

  if (value < INT32_MIN) {
    s->faults++;
    return INT32_MIN;
  }

  return (int32_t)value;
}

/* Fixed-point addition */

static int32_t q20_add(int32_t a, int32_t b, State_q20 *s) {
  return q20_saturate((int64_t)a + b, s);
}

/* Fixed-point subtraction */

static int32_t q20_subtract(int32_t a, int32_t b, State_q20 *s) {
  return q20_saturate((int64_t)a - b, s);
}

/* Fixed-point negation */

static int32_t q20_negate(int32_t value, State_q20 *s) {
  return q20_saturate(-(int64_t)value, s);
}

/* Fixed-point multiplication */

static int32_t q20_multiply(int32_t a, int32_t b, State_q20 *s) {
  int64_t product = (int64_t)a * b;

  /* Use the magnitude for symmetric rounding */
  int64_t magnitude = product < 0 ? -product : product;

  /* Restore Q12.20 scaling and round */
  magnitude = (magnitude + Q_SCALE / 2) / Q_SCALE;

  /* Restore the sign */
  int64_t result = product < 0 ? -magnitude : magnitude;

  return q20_saturate(result, s);
}

/* Fixed-point division */

static int32_t q20_divide(int32_t a, int32_t b, State_q20 *s) {
  if (b == 0) {
    s->faults++;

    return a < 0 ? INT32_MIN : INT32_MAX;
  }

  /* Preserve the fractional bits during division */
  int64_t numerator = (int64_t)a * Q_SCALE;
  int64_t denominator = b;

  int64_t numerator_abs = numerator < 0 ? -numerator : numerator;

  int64_t denominator_abs = denominator < 0 ? -denominator : denominator;

  /* Divide and round to the nearest integer */
  int64_t magnitude = (numerator_abs + denominator_abs / 2) / denominator_abs;

  /* Restore the sign */
  int64_t result =
      (numerator < 0) != (denominator < 0) ? -magnitude : magnitude;

  return q20_saturate(result, s);
}

/* Integral causality - Q12.20 fixed-point */

int32_t int_q20(const int32_t z[3], State_q20 *s, const Params_q20 *p,
                int32_t Ts) {
  int32_t p1 = s->p1;
  int32_t p2 = s->p2;

  /* Flow between tank 1 and tank 2 */
  int32_t pressure_difference = q20_subtract(p1, p2, s);

  int32_t q1 = q20_divide(pressure_difference, p->Rv1, s);

  /* Tank 1 dynamics */
  int32_t flow_difference_1 = q20_subtract(z[SENSOR_Q0], q1, s);

  int32_t dp1 = q20_divide(flow_difference_1, p->CT1, s);

  /* Tank 2 dynamics */
  int32_t flow_difference_2 = q20_subtract(q1, z[SENSOR_Q2], s);

  int32_t dp2 = q20_divide(flow_difference_2, p->CT2, s);

  /* Compare estimated and measured pressure */
  int32_t residual = q20_subtract(p1, z[SENSOR_P1], s);

  /* Explicit Euler integration */
  int32_t delta_p1 = q20_multiply(Ts, dp1, s);

  s->p1 = q20_add(p1, delta_p1, s);

  int32_t delta_p2 = q20_multiply(Ts, dp2, s);

  s->p2 = q20_add(p2, delta_p2, s);

  return residual;
}

/* Derivative causality - Q12.20 fixed-point */

int32_t diff_q20(const int32_t z[3], State_q20 *s, const Params_q20 *p,
                 int32_t Ts) {
  int32_t p1 = z[SENSOR_P1];

  /* Backward difference */
  int32_t delta_p1 = q20_subtract(p1, s->p1, s);

  int32_t dp1 = q20_divide(delta_p1, Ts, s);

  /* Reconstruct the internal flow */
  int32_t negative_CT1 = q20_negate(p->CT1, s);

  int32_t flow_term = q20_multiply(negative_CT1, dp1, s);

  int32_t q1 = q20_add(flow_term, z[SENSOR_Q0], s);

  /* Reconstruct the pressure in tank 2 */
  int32_t negative_Rv1 = q20_negate(p->Rv1, s);

  int32_t pressure_term = q20_multiply(negative_Rv1, q1, s);

  int32_t p2 = q20_add(pressure_term, p1, s);

  /* Backward difference */
  int32_t delta_p2 = q20_subtract(p2, s->p2, s);

  int32_t dp2 = q20_divide(delta_p2, Ts, s);

  /* Evaluate the mass balance of tank 2 */
  int32_t negative_dp2 = q20_negate(dp2, s);

  int32_t flow_difference = q20_subtract(q1, z[SENSOR_Q2], s);

  int32_t expected_dp2 = q20_divide(flow_difference, p->CT2, s);

  int32_t residual = q20_add(negative_dp2, expected_dp2, s);

  /* Store pressures for the next sample */
  s->p1 = p1;
  s->p2 = p2;

  return residual;
}
