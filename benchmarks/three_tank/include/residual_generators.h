#ifndef RESIDUAL_GENERATORS_H
#define RESIDUAL_GENERATORS_H
#include <stdint.h>
#define Q_FRAC 20
#define Q_SCALE INT32_C(1048576)
#define DECL(T, S)                                                             \
  typedef struct {                                                             \
    T Rv1, CT1, CT2;                                                           \
  } Params_##S;                                                                \
  typedef struct {                                                             \
    T p1, p2;                                                                  \
  } State_##S;                                                                 \
  T int_##S(const T z[3], State_##S *s, const Params_##S *p, T Ts);            \
  T diff_##S(const T z[3], State_##S *s, const Params_##S *p, T Ts);
DECL(double, f64)
DECL(float, f32)
#undef DECL
typedef struct {
  int32_t Rv1, CT1, CT2;
} Params_q20;
typedef struct {
  int32_t p1, p2;
  uint32_t faults;
} State_q20;
int32_t int_q20(const int32_t z[3], State_q20 *s, const Params_q20 *p,
                int32_t Ts);
int32_t diff_q20(const int32_t z[3], State_q20 *s, const Params_q20 *p,
                 int32_t Ts);
#endif
