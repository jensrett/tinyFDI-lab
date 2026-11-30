
#ifndef RESIDUAL_GENERATORS_H
#define RESIDUAL_GENERATORS_H

#include <stdint.h>

/* Q12.20 fixed-point representation */
#define Q_FRAC 20
#define Q_SCALE INT32_C(1048576)

/* Double-precision floating-point (float64) */

typedef struct {
  double Rv1;
  double CT1;
  double CT2;
} Params_f64;

typedef struct {
  double p1;
  double p2;
} State_f64;

double int_f64(const double z[3], State_f64 *s, const Params_f64 *p, double Ts);

double diff_f64(const double z[3], State_f64 *s, const Params_f64 *p,
                double Ts);

/* Single-precision floating-point (float32) */

typedef struct {
  float Rv1;
  float CT1;
  float CT2;
} Params_f32;

typedef struct {
  float p1;
  float p2;
} State_f32;

float int_f32(const float z[3], State_f32 *s, const Params_f32 *p, float Ts);

float diff_f32(const float z[3], State_f32 *s, const Params_f32 *p, float Ts);

/* Signed Q12.20 fixed-point */

typedef struct {
  int32_t Rv1;
  int32_t CT1;
  int32_t CT2;
} Params_q20;

typedef struct {
  int32_t p1;
  int32_t p2;

  /* Arithmetic fault counter */
  uint32_t faults;
} State_q20;

int32_t int_q20(const int32_t z[3], State_q20 *s, const Params_q20 *p,
                int32_t Ts);

int32_t diff_q20(const int32_t z[3], State_q20 *s, const Params_q20 *p,
                 int32_t Ts);

#endif /* RESIDUAL_GENERATORS_H */
