
#include "residual_generators.h"
#include "vectors.h"

#include <math.h>
#include <stddef.h>
#include <stdint.h>

#include <zephyr/kernel.h>
#include <zephyr/sys/printk.h>

/* Model parameters */

static const Params_f64 p_f64 = {1.0, 1.0, 1.0};
static const Params_f32 p_f32 = {1.0f, 1.0f, 1.0f};
static const Params_q20 p_q20 = {Q_SCALE, Q_SCALE, Q_SCALE};

/* Sampling time */

static const double Ts_f64 = 0.02;
static const float Ts_f32 = 0.02f;
static const int32_t Ts_q20 = 20972;

/* Output buffers */

static double out_f64[N_SAMPLES];
static float out_f32[N_SAMPLES];
static int32_t out_q20[N_SAMPLES];

/*
 * Measurement markers for Renode.
 *
 * Renode uses hooks at these functions to read
 * the processor instruction counter.
 */

__attribute__((noipa, used)) void int_f64_start(void) {
  __asm__ volatile("" ::: "memory");
}

__attribute__((noipa, used)) void int_f64_end(void) {
  __asm__ volatile("" ::: "memory");
}

__attribute__((noipa, used)) void diff_f64_start(void) {
  __asm__ volatile("" ::: "memory");
}

__attribute__((noipa, used)) void diff_f64_end(void) {
  __asm__ volatile("" ::: "memory");
}

__attribute__((noipa, used)) void int_f32_start(void) {
  __asm__ volatile("" ::: "memory");
}

__attribute__((noipa, used)) void int_f32_end(void) {
  __asm__ volatile("" ::: "memory");
}

__attribute__((noipa, used)) void diff_f32_start(void) {
  __asm__ volatile("" ::: "memory");
}

__attribute__((noipa, used)) void diff_f32_end(void) {
  __asm__ volatile("" ::: "memory");
}

__attribute__((noipa, used)) void int_q20_start(void) {
  __asm__ volatile("" ::: "memory");
}

__attribute__((noipa, used)) void int_q20_end(void) {
  __asm__ volatile("" ::: "memory");
}

__attribute__((noipa, used)) void diff_q20_start(void) {
  __asm__ volatile("" ::: "memory");
}

__attribute__((noipa, used)) void diff_q20_end(void) {
  __asm__ volatile("" ::: "memory");
}

/* Numerical validation */

static unsigned validate_f64(double actual, double expected) {
  const double abs_tol = 1e-9;
  const double rel_tol = 1e-9;

  if (!isfinite(actual)) {
    return 1;
  }

  double error = fabs(actual - expected);
  double tolerance = abs_tol + rel_tol * fabs(expected);

  return error > tolerance;
}

static unsigned validate_f32(float actual, float expected) {
  const float abs_tol = 2e-5f;
  const float rel_tol = 2e-6f;

  if (!isfinite(actual)) {
    return 1;
  }

  float error = fabsf(actual - expected);
  float tolerance = abs_tol + rel_tol * fabsf(expected);

  return error > tolerance;
}

static unsigned validate_q20(int32_t actual, int32_t expected) {
  return actual != expected;
}

/* Integral residual generator: float64 */

static void benchmark_int_f64(void) {
  State_f64 state = {3.0, 2.0};

  unsigned errors = 0;
  unsigned key;

  /* Instruction measurement */

  key = irq_lock();

  int_f64_start();

  for (size_t i = 0; i < N_SAMPLES; i++) {
    out_f64[i] = int_f64(z_f64[i], &state, &p_f64, Ts_f64);
  }

  int_f64_end();

  irq_unlock(key);

  /* Compare against host reference */

  for (size_t i = 0; i < N_SAMPLES; i++) {
    errors += validate_f64(out_f64[i], expected_int_f64[i]);
  }

  printk("int_f64_ERRORS: %u\n", errors);

  printk("int_f64_MEMORY: %u,%u\n", (unsigned)sizeof(state),
         (unsigned)sizeof(p_f64));
}

/* Derivative residual generator: float64 */

static void benchmark_diff_f64(void) {
  State_f64 state = {3.0, 2.0};

  unsigned errors = 0;
  unsigned key;

  key = irq_lock();

  diff_f64_start();

  for (size_t i = 0; i < N_SAMPLES; i++) {
    out_f64[i] = diff_f64(z_f64[i], &state, &p_f64, Ts_f64);
  }

  diff_f64_end();

  irq_unlock(key);

  for (size_t i = 0; i < N_SAMPLES; i++) {
    errors += validate_f64(out_f64[i], expected_diff_f64[i]);
  }

  printk("diff_f64_ERRORS: %u\n", errors);

  printk("diff_f64_MEMORY: %u,%u\n", (unsigned)sizeof(state),
         (unsigned)sizeof(p_f64));
}

/* Integral residual generator: float32 */

static void benchmark_int_f32(void) {
  State_f32 state = {3.0f, 2.0f};

  unsigned errors = 0;
  unsigned key;

  key = irq_lock();

  int_f32_start();

  for (size_t i = 0; i < N_SAMPLES; i++) {
    out_f32[i] = int_f32(z_f32[i], &state, &p_f32, Ts_f32);
  }

  int_f32_end();

  irq_unlock(key);

  for (size_t i = 0; i < N_SAMPLES; i++) {
    errors += validate_f32(out_f32[i], expected_int_f32[i]);
  }

  printk("int_f32_ERRORS: %u\n", errors);

  printk("int_f32_MEMORY: %u,%u\n", (unsigned)sizeof(state),
         (unsigned)sizeof(p_f32));
}

/* Derivative residual generator: float32 */

static void benchmark_diff_f32(void) {
  State_f32 state = {3.0f, 2.0f};

  unsigned errors = 0;
  unsigned key;

  key = irq_lock();

  diff_f32_start();

  for (size_t i = 0; i < N_SAMPLES; i++) {
    out_f32[i] = diff_f32(z_f32[i], &state, &p_f32, Ts_f32);
  }

  diff_f32_end();

  irq_unlock(key);

  for (size_t i = 0; i < N_SAMPLES; i++) {
    errors += validate_f32(out_f32[i], expected_diff_f32[i]);
  }

  printk("diff_f32_ERRORS: %u\n", errors);

  printk("diff_f32_MEMORY: %u,%u\n", (unsigned)sizeof(state),
         (unsigned)sizeof(p_f32));
}

/* Integral residual generator: Q12.20 */

static void benchmark_int_q20(void) {
  State_q20 state = {3 * Q_SCALE, 2 * Q_SCALE, 0};

  unsigned errors = 0;
  unsigned key;

  key = irq_lock();

  int_q20_start();

  for (size_t i = 0; i < N_SAMPLES; i++) {
    out_q20[i] = int_q20(z_q20[i], &state, &p_q20, Ts_q20);
  }

  int_q20_end();

  irq_unlock(key);

  for (size_t i = 0; i < N_SAMPLES; i++) {
    errors += validate_q20(out_q20[i], expected_int_q20[i]);
  }

  printk("int_q20_ERRORS: %u\n", errors);

  printk("int_q20_FAULTS: %u\n", (unsigned)state.faults);

  printk("int_q20_MEMORY: %u,%u\n", (unsigned)sizeof(state),
         (unsigned)sizeof(p_q20));
}

/* Derivative residual generator: Q12.20 */

static void benchmark_diff_q20(void) {
  State_q20 state = {3 * Q_SCALE, 2 * Q_SCALE, 0};

  unsigned errors = 0;
  unsigned key;

  key = irq_lock();

  diff_q20_start();

  for (size_t i = 0; i < N_SAMPLES; i++) {
    out_q20[i] = diff_q20(z_q20[i], &state, &p_q20, Ts_q20);
  }

  diff_q20_end();

  irq_unlock(key);

  for (size_t i = 0; i < N_SAMPLES; i++) {
    errors += validate_q20(out_q20[i], expected_diff_q20[i]);
  }

  printk("diff_q20_ERRORS: %u\n", errors);

  printk("diff_q20_FAULTS: %u\n", (unsigned)state.faults);

  printk("diff_q20_MEMORY: %u,%u\n", (unsigned)sizeof(state),
         (unsigned)sizeof(p_q20));
}

/* Benchmark entry point */

int main(void) {
  printk("DATASET: %s\n", DATASET_NAME);
  printk("SAMPLES: %u\n", (unsigned)N_SAMPLES);

  benchmark_int_f64();
  benchmark_diff_f64();

  benchmark_int_f32();
  benchmark_diff_f32();

  benchmark_int_q20();
  benchmark_diff_q20();

  printk("BENCHMARK_FINISHED\n");

  return 0;
}
