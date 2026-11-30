<p align="center">
  <img src="../../assets/logo.png"
       width="75%"
       alt="TinyFDI Logo">
</p>

<p align="center">
  <strong>
    Resource-Aware Fault Diagnosis and Sensor Data Assurance
    for Embedded and Connected Systems
  </strong>
</p>

<p align="center">
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-blue.svg">
  </a>
  <img src="https://img.shields.io/badge/Status-Early%20Development-yellow.svg">
</p>

# Three-Tank Embedded Fault Diagnosis Benchmark

This benchmark investigates the impact of residual generator causality and numerical representation on computational cost and numerical accuracy in embedded fault diagnosis. Two residual generators derived from the same minimally structurally overdetermined (MSO) equation set are evaluated using three numerical representations.

## Three-Tank System Model

The benchmark is based on the Three-Tank reference model of the [Fault Diagnosis Toolbox](https://faultdiagnosistoolbox.github.io/).

As illustrated in the figure, the system consists of three interconnected water tanks with hydraulic capacitances $C_{T1}$, $C_{T2}$, and $C_{T3}$ and hydraulic resistances $R_{V1}$, $R_{V2}$, and $R_{V3}$. The available sensor measurements are the pressure in the first tank ($y_1 = p_1$), the flow rate between the second and third tanks ($y_2 = q_2$), and the inlet flow rate ($y_3 = q_0$).

<p align="center">
  <img src="three_tank.svg" width="85%" alt="Three-Tank System Model">
  <br>
  <em>Three-Tank reference model including sensor measurements and modeled fault locations.</em>
</p>

The pressure-dependent flow relationships and tank mass balance equations provide analytical redundancy between the sensor measurements.

## Residual Generators

Two residual generators are derived from MSO 2 of the reference model using integral and derivative causality. The following equations describe the nominal, continuous-time residual generators.

### Integral causality (INT)

The pressures in the first and second tanks are reconstructed by integrating the system dynamics:

$$
\hat{q}_1 = \frac{\hat{p}_1-\hat{p}_2}{R_{V1}}
$$

$$
\dot{\hat{p}}_1 = \frac{y_3-\hat{q}_1}{C_{T1}}
$$

$$
\dot{\hat{p}}_2 = \frac{\hat{q}_1-y_2}{C_{T2}}
$$

The residual is the difference between the reconstructed and measured pressure:

$$
r_{\mathrm{int}} = \hat{p}_1-y_1
$$

### Derivative causality (DIFF)

Alternatively, the internal flow rate and the pressure in the second tank are reconstructed by differentiating the measured pressure:

$$
\hat{q}_1 = y_3-C_{T1}\frac{dy_1}{dt}
$$

$$
\hat{p}_2 = y_1-R_{V1}\hat{q}_1
$$

The residual is obtained from the mass balance equation of the second tank:

$$
r_{\mathrm{diff}} = \frac{\hat{q}_1-y_2}{C_{T2}}-\frac{d\hat{p}_2}{dt}
$$

Both residuals are ideally zero under nominal conditions, assuming an exact model, noise-free measurements and consistent initialization. Integral causality is implemented using explicit Euler integration, while derivative causality uses backward differences.

## Benchmark Configuration

The Fault Diagnosis Toolbox generates C/C++ residual generator code intended for integration into Python-based environments. For this benchmark, the equations were manually adapted into standalone C implementations using float64, float32, and signed Q12.20 fixed-point arithmetic. The six implementations are not outputs of an automated TinyFDI code generator.

Synthetic sensor data generated from the reference model are used for numerical validation and embedded benchmarking. Seven scenarios are evaluated on the host. The default emulated-target benchmark uses 1,000 samples of the `fV1_noise` scenario at a sampling interval of 0.02 s.

### Reference environment

| Component | Version / configuration |
|---|---|
| Host | Ubuntu 24.04 under WSL2 |
| Python | 3.12.3 |
| Zephyr | v4.3.0 (`3568e1b6d5cdd51a6b964a2a1d6d29200fea2056`) |
| Zephyr SDK | 0.17.4 |
| ARM GCC | 12.2.0 |
| Target | `stm32f4_disco`, STM32F407 / Cortex-M4F |
| Renode | 1.17.1 (official release) |
| Robot Framework | 6.1 |
| Fault Diagnosis Toolbox | 0.12.6 (optional reference generation) |
| Build configuration | Hardware FPU enabled, size optimization |

### Measurement and validation

Renode instruction-counter hooks measure dynamic instructions executed by each residual generator loop. The counts include loop overhead, memory accesses and function calls but exclude initialization, input conversion, UART output and numerical validation. Interrupts are locked during each measurement.

Host implementations are compared with the corresponding float64 references, and emulated-target outputs are checked against the corresponding host implementations. The fixed-point implementation uses rounding, saturation and arithmetic checks with 64-bit intermediates. Arithmetic faults are monitored during validation.

## Results

The following results were obtained for the `fV1_noise` scenario. Reductions are calculated relative to the float64 implementation of the same causality.

| Causality | Representation | Instructions/sample | Reduction vs. float64 | Max. absolute error | State size |
|---|---|---:|---:|---:|---:|
| Integral | float64 | 674.978 | — | 0 | 16 B |
| Integral | float32 | 33.006 | 95.11% | 1.496e-6 | 8 B |
| Integral | Q12.20 | 480.888 | 28.76% | 8.100e-6 | 12 B |
| Derivative | float64 | 1745.847 | — | 0 | 16 B |
| Derivative | float32 | 31.007 | 98.22% | 1.178e-3 | 8 B |
| Derivative | Q12.20 | 522.869 | 70.05% | 4.994e-3 | 12 B |

<p align="center">
  <img src="instruction_counts.svg" width="85%" alt="Dynamic instruction counts per sample">
</p>

Float32 achieves the lowest dynamic instruction counts for both causalities. This is consistent with the Cortex-M4F hardware support for single-precision floating-point arithmetic, whereas double-precision arithmetic requires software support. The checked fixed-point baseline incurs additional costs from its 64-bit intermediate arithmetic and safety checks. The results should not be generalized to optimized fixed-point implementations or other processors.

Numerical errors are reported against the respective float64 reference. The integral and derivative residuals have different physical units (pressure and pressure per unit time, respectively) and different diagnostic behavior. Differentiation can amplify measurement noise. Numerical agreement and lower instruction counts do not demonstrate equivalent fault detection or isolation performance. No diagnostic thresholds or detection metrics are evaluated here. Instruction counts are not measurements of execution time or energy, and state sizes do not represent total memory footprints.

Full results: [`results/comparison.csv`](results/comparison.csv), [`results/numerical.csv`](results/numerical.csv), and [`results/renode_fV1_noise.csv`](results/renode_fV1_noise.csv).
