#include "residual_generators.h"
#include <limits.h>
/* Same operation order as the FDT generated cores. No reciprocal folding. */
#define REAL(T, S)                                                             \
  T int_##S(const T z[3], State_##S *s, const Params_##S *p, T Ts) {           \
    T p1 = s->p1, p2 = s->p2;                                                  \
    T q1 = (p1 - p2) / p->Rv1;                                                 \
    T dp1 = (z[2] - q1) / p->CT1, dp2 = (q1 - z[1]) / p->CT2;                  \
    T r = p1 - z[0];                                                           \
    s->p1 = p1 + Ts * dp1;                                                     \
    s->p2 = p2 + Ts * dp2;                                                     \
    return r;                                                                  \
  }                                                                            \
  T diff_##S(const T z[3], State_##S *s, const Params_##S *p, T Ts) {          \
    T p1 = z[0], dp1 = (p1 - s->p1) / Ts;                                      \
    T q1 = -p->CT1 * dp1 + z[2];                                               \
    T p2 = -p->Rv1 * q1 + p1;                                                  \
    T dp2 = (p2 - s->p2) / Ts;                                                 \
    T r = -dp2 + (q1 - z[1]) / p->CT2;                                         \
    s->p1 = p1;                                                                \
    s->p2 = p2;                                                                \
    return r;                                                                  \
  }
REAL(double, f64)
REAL(float, f32)
#undef REAL
/* Signed Q12.20 (12 bits including sign). Round nearest, ties away from zero.
 * Saturate every primitive, count saturation/division-by-zero events.
 * All intermediates bounded by int64_t; no signed shifting or wraparound. */
static int32_t sat(int64_t x, State_q20 *s) {
  if (x > INT32_MAX) {
    s->faults++;
    return INT32_MAX;
  }
  if (x < INT32_MIN) {
    s->faults++;
    return INT32_MIN;
  }
  return (int32_t)x;
}
static int32_t add(int32_t a, int32_t b, State_q20 *s) {
  return sat((int64_t)a + b, s);
}
static int32_t sub(int32_t a, int32_t b, State_q20 *s) {
  return sat((int64_t)a - b, s);
}
static int32_t neg(int32_t a, State_q20 *s) { return sat(-(int64_t)a, s); }
static int32_t mul(int32_t a, int32_t b, State_q20 *s) {
  int64_t x = (int64_t)a * b;
  int64_t m = x < 0 ? -x : x;
  m = (m + Q_SCALE / 2) / Q_SCALE;
  return sat(x < 0 ? -m : m, s);
}
static int32_t divq(int32_t a, int32_t b, State_q20 *s) {
  if (!b) {
    s->faults++;
    return a < 0 ? INT32_MIN : INT32_MAX;
  }
  int64_t x = (int64_t)a * Q_SCALE, d = b;
  int64_t m = x < 0 ? -x : x, n = d < 0 ? -d : d;
  m = (m + n / 2) / n;
  return sat((x < 0) != (d < 0) ? -m : m, s);
}
int32_t int_q20(const int32_t z[3], State_q20 *s, const Params_q20 *p,
                int32_t Ts) {
  int32_t p1 = s->p1, p2 = s->p2;
  int32_t q1 = divq(sub(p1, p2, s), p->Rv1, s);
  int32_t dp1 = divq(sub(z[2], q1, s), p->CT1, s);
  int32_t dp2 = divq(sub(q1, z[1], s), p->CT2, s);
  int32_t r = sub(p1, z[0], s);
  s->p1 = add(p1, mul(Ts, dp1, s), s);
  s->p2 = add(p2, mul(Ts, dp2, s), s);
  return r;
}
int32_t diff_q20(const int32_t z[3], State_q20 *s, const Params_q20 *p,
                 int32_t Ts) {
  int32_t p1 = z[0], dp1 = divq(sub(p1, s->p1, s), Ts, s);
  int32_t q1 = add(mul(neg(p->CT1, s), dp1, s), z[2], s);
  int32_t p2 = add(mul(neg(p->Rv1, s), q1, s), p1, s);
  int32_t dp2 = divq(sub(p2, s->p2, s), Ts, s);
  int32_t a = neg(dp2, s), b = divq(sub(q1, z[1], s), p->CT2, s);
  int32_t r = add(a, b, s);
  s->p1 = p1;
  s->p2 = p2;
  return r;
}
