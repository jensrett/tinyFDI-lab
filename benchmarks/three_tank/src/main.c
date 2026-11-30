#include "residual_generators.h"
#include "vectors.h"
#include <math.h>
#include <stddef.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/printk.h>
/* Typed input/output; no conversion, validation or UART inside measurement.
 * Separate translation unit for kernels; compiler barriers around markers. */
#define MARK(n)                                                                \
  __attribute__((noipa, used)) void n(void) {                                  \
    __asm__ volatile("" ::: "memory");                                         \
  }
#define MARKS(n) MARK(n##_start) MARK(n##_end)
MARKS(int_f64)
MARKS(diff_f64) MARKS(int_f32) MARKS(diff_f32) MARKS(int_q20)
    MARKS(diff_q20) static const Params_f64 p_f64 = {1.0, 1.0, 1.0};
static const Params_f32 p_f32 = {1.0f, 1.0f, 1.0f};
static const Params_q20 p_q20 = {Q_SCALE, Q_SCALE, Q_SCALE};
static double out_f64[N_SAMPLES];
static float out_f32[N_SAMPLES];
static int32_t out_q20[N_SAMPLES];
static unsigned bad_f64(double a, double b) {
  return !isfinite(a) || fabs(a - b) > 1e-9 + 1e-9 * fabs(b);
}
static unsigned bad_f32(float a, float b) {
  return !isfinite(a) || fabsf(a - b) > 2e-5f + 2e-6f * fabsf(b);
}
static unsigned bad_q20(int32_t a, int32_t b) { return a != b; }
#define RUN(ca, ty, init1, init2, ts)                                          \
  do {                                                                         \
    State_##ty s = {init1, init2};                                             \
    unsigned key = irq_lock();                                                 \
    ca##_##ty##_start();                                                       \
    for (size_t i = 0; i < N_SAMPLES; i++)                                     \
      out_##ty[i] = ca##_##ty(z_##ty[i], &s, &p_##ty, ts);                     \
    ca##_##ty##_end();                                                         \
    irq_unlock(key);                                                           \
    unsigned errors = 0;                                                       \
    for (size_t i = 0; i < N_SAMPLES; i++)                                     \
      errors += bad_##ty(out_##ty[i], expected_##ca##_##ty[i]);                \
    printk(#ca "_" #ty "_ERRORS: %u\n", errors);                               \
    printk(#ca "_" #ty "_MEMORY: %u,%u\n", (unsigned)sizeof(s),                \
           (unsigned)sizeof(p_##ty));                                          \
  } while (0)
/* Fixed-point fault counter is part of the measured implementation. */
#define RUN_Q(ca)                                                              \
  do {                                                                         \
    State_q20 s = {3 * Q_SCALE, 2 * Q_SCALE, 0};                               \
    unsigned key = irq_lock();                                                 \
    ca##_q20_start();                                                          \
    for (size_t i = 0; i < N_SAMPLES; i++)                                     \
      out_q20[i] = ca##_q20(z_q20[i], &s, &p_q20, 20972);                      \
    ca##_q20_end();                                                            \
    irq_unlock(key);                                                           \
    unsigned errors = 0;                                                       \
    for (size_t i = 0; i < N_SAMPLES; i++)                                     \
      errors += bad_q20(out_q20[i], expected_##ca##_q20[i]);                   \
    printk(#ca "_q20_ERRORS: %u\n", errors);                                   \
    printk(#ca "_q20_FAULTS: %u\n", (unsigned)s.faults);                       \
    printk(#ca "_q20_MEMORY: %u,%u\n", (unsigned)sizeof(s),                    \
           (unsigned)sizeof(p_q20));                                           \
  } while (0)
int main(void) {
  printk("DATASET: %s\n", DATASET_NAME);
  printk("SAMPLES: %u\n", (unsigned)N_SAMPLES);
  RUN(int, f64, 3.0, 2.0, 0.02);
  RUN(diff, f64, 3.0, 2.0, 0.02);
  RUN(int, f32, 3.0f, 2.0f, 0.02f);
  RUN(diff, f32, 3.0f, 2.0f, 0.02f);
  RUN_Q(int);
  RUN_Q(diff);
  printk("BENCHMARK_FINISHED\n");
  return 0;
}
