# Three-Tank Embedded Fault Diagnosis Benchmark

This benchmark compares integral (INT) and derivative (DIFF) causality for the same minimally structurally overdetermined (MSO) equation set of the Three-Tank system, using float64, float32 and signed Q12.20 arithmetic. The six residual generators are manually ported standalone C implementations, not outputs of an automated TinyFDI embedded code generator.

## Reference environment

| Component | Version / configuration |
|---|---|
| Host | Ubuntu under WSL2 |
| Python | 3.12.3 |
| Zephyr | v4.3.0 (`3568e1b6d5cdd51a6b964a2a1d6d29200fea2056`) |
| Zephyr SDK | 0.17.4 |
| ARM GCC | 12.2.0 |
| Target | `stm32f4_disco`, STM32F407 / Cortex-M4F |
| Renode | 1.17.1 (official release) |
| Robot Framework | 6.1 |
| Fault Diagnosis Toolbox | 0.12.6 (optional reference generation) |
| Zephyr configuration | `CONFIG_FPU=y`, `CONFIG_FPU_SHARING=y`, `CONFIG_SIZE_OPTIMIZATIONS=y` |

See [`setup/`](../../setup/) for dependency versions, module revisions and the experimental installer.

## Reproduction

From the repository root, after installing the dependencies:

```bash
bash benchmarks/three_tank/run_benchmark.sh
```

The runner prepares host reference results and target vectors, rebuilds the Zephyr firmware, runs the Robot Framework test in Renode and merges the resulting CSV files. The default target scenario is `fV1_noise`; host preparation evaluates all seven supplied scenarios. The runner was successfully tested in the existing reference environment. A clean installation using `setup/install_dependencies.sh` remains unverified.

The default dependency paths are `~/workspace/zephyrproject`, `~/workspace/.venv`, `~/zephyr-sdk-0.17.4`, `~/tools/renode` and `~/tools/renode-venv`. The runner supports the environment variables `ZEPHYR_WORKSPACE`, `ZEPHYR_VENV`, `ZEPHYR_SDK_INSTALL_DIR`, `RENODE_DIR` and `RENODE_VENV` for alternative locations. Host preparation requires Python 3 and a host C compiler (`cc`).

The Robot test uses the STM32F4 Discovery board model, UART2 and `ExecutedInstructions` hooks. It validates outputs and memory structures, checks zero fixed-point arithmetic faults and writes `results/renode_fV1_noise.csv` only after all checks pass. `compare.py` merges the measured counts with `results/numerical.csv` into `results/comparison.csv`. A failed run does not produce a new measurement CSV; previous files may remain. Only use results from a successful run.

### Other scenarios

To evaluate another scenario on the emulated target, run `scripts/prepare.py --scenario NAME` using Python, rebuild the ELF with `west build`, and run `renode-test --show-log --variable SCENARIO:NAME tests/benchmark.robot` in the benchmark directory. Supported names are `nominal`, `fV1`, `fT1`, `fT2`, `fV3`, `noise` and `fV1_noise`. The Robot scenario must match the generated header; UART verification catches mismatches. The automated runner currently uses only `fV1_noise` for target measurement.

## Methodology


- Inputs: y1=p1, y2=q2, y3=q0. 1,000 samples at Ts=0.02 s, initial p1=3, p2=2, all model parameters=1. The original FDT float64 reference values are retained in the supplied reference CSV files. The simulator uses RK4 with zero-order held input and fault per step; INT uses explicit Euler; DIFF uses backward differences.
- Float32 uses the same expression order as float64; no fast-math or floating-point contraction. Hardware FPU is enabled in the Zephyr configuration; actual instructions depend on ABI/compiler configuration. All inputs are preconverted to their native representation, so conversion and validation are outside the measured instruction-count interval. No reciprocal precomputation is used. The compiler may still optimize arithmetic according to its settings.
- Fixed point uses signed 32-bit Q12.20 (12 bits including sign), range [-2048, 2048-2^-20], LSB 2^-20. Every primitive rounds where needed to nearest (ties away from zero), saturates, and counts saturation or zero division. Multiplication and division use 64-bit intermediates. Ts is quantized to 20972/1048576. This is a safe baseline, not an optimized fixed-point backend; 64-bit integer division and checks can be expensive. The arithmetic fault counter is included in the measured state and cost. No guarantee for other input ranges or arbitrary parameters.
- All six loops execute the same number of samples and store native results; markers exclude initialization, UART, conversion and validation. Counts include loop, loads/stores and calls; IRQs are locked during each measurement. Counts are dynamic instruction counts in Renode, not cycle counts, WCET, power or energy. Different inputs can change software arithmetic execution paths.
- Host F64 is checked against the original FDT CSV to 1e-9 absolute plus 1e-9 relative. Target results are checked against the corresponding host implementation: F64 same tolerance, F32 2e-5 absolute plus 2e-6 relative, Q20 exact integer equality. This checks port consistency, not diagnostic adequacy. Host numerical deviations are reported relative to FDT F64 for the same causality. INT residual units are pressure, DIFF pressure/time; do not compare absolute residual magnitudes across causalities. RMS windows: pre 1–5 s, fault window 6–10 s (end exclusive). No thresholds, fault isolation, false alarm rates or detection latency are claimed.
- State/parameter sizes are verified on target. The test image contains all variants and datasets; its total Flash/RAM is not an individual variant footprint. Individual Flash or stack cost requires separate builds or a suitable call-graph/stack analysis. Benchmark buffers and shared data are excluded from state sizes.

## Reference results

Scenario `fV1_noise`, 1,000 samples, Renode 1.17.1 official release.

| Variant | Total instructions | Instructions/sample | Reduction vs. F64 | Max. abs. error | RMSE | State (B) | Parameters (B) |
|---|---:|---:|---:|---:|---:|---:|---:|
| INT F64 | 674979 | 674.979 | 0.00% | 0 | 0 | 16 | 24 |
| INT F32 | 33006 | 33.006 | 95.11% | 1.496e-6 | 7.580e-7 | 8 | 12 |
| INT Q20 | 480888 | 480.888 | 28.76% | 8.100e-6 | 4.656e-6 | 12 | 12 |
| DIFF F64 | 1745847 | 1745.847 | 0.00% | 0 | 0 | 16 | 24 |
| DIFF F32 | 31007 | 31.007 | 98.22% | 1.178e-3 | 4.381e-4 | 8 | 12 |
| DIFF Q20 | 522869 | 522.869 | 70.05% | 4.994e-3 | 1.759e-3 | 12 | 12 |

All six variants report zero arithmetic faults in the supplied comparison CSV. Numerical errors are host-side deviations from the corresponding float64 reference. Zero error for float64 denotes the reference convention, not an assertion of exact physical modeling. Savings are calculated separately for each causality.

![Dynamic instruction counts per sample](instruction_counts.svg)

The float32 implementations have the lowest instruction counts in this experiment. The checked fixed-point baseline is more expensive than float32 on this target; its 64-bit intermediate arithmetic and safety checks are relevant to this result. The outcome should not be generalized to optimized fixed-point implementations or other processors.

The derivative residual is sensitive to measurement noise, and the two causalities have different residual units and diagnostic behavior. Numerical agreement and lower instruction counts do not demonstrate equivalent detection or isolation performance. No diagnostic thresholds or detection metrics are evaluated here.

Full results: [`results/comparison.csv`](results/comparison.csv), [`results/numerical.csv`](results/numerical.csv), [`results/renode_fV1_noise.csv`](results/renode_fV1_noise.csv).

## Files

- `src/residual_generators.c`, `include/residual_generators.h`: six standalone C implementations.
- `src/main.c`: Zephyr benchmark, validation and measurement markers.
- `scripts/prepare.py`: host build, all-scenario numerical analysis and target vector export.
- `tests/benchmark.robot`: automated target measurement and CSV export.
- `scripts/compare.py`: merged result table with savings against each causality's float64 baseline.
- `datasets/`: original sensor time series and FDT reference residuals.
- `models/three_tank/`: structural model and original simulation script for optional regeneration.

## Optional regeneration of original FDT references

In a separate modeling virtual environment, install `requirements-model.txt`, change into `models/three_tank`, run `python model.py`, then build both generated extensions using their `*_setup.py build_ext --inplace` commands, and run `python simulate_three_tank.py`. Copy the seven scenario CSVs (not summary.csv) from `results_exp04` into `datasets/`, then rerun preparation. Record dependency versions for published experiments. The full regeneration workflow has not been revalidated for this release; supplied original CSVs are already available.

## Validation and limitations

The host evaluation covers 42 scenario/variant combinations. The Zephyr firmware has been built and the default scenario has been successfully validated and measured in Renode, including after switching to the official Renode release. The automated benchmark runner has also completed successfully. A clean dependency installation and full regeneration of the original FDT reference datasets remain unverified. No physical-board timing or energy measurements are reported.

## Attribution

The model and original reference residual generation are based on the [Fault Diagnosis Toolbox](https://github.com/faultdiagnosistoolbox/faultdiagnosistoolbox), version 0.12.6.
