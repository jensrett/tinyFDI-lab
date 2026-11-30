# TinyFDI

**Resource-Aware Fault Diagnosis and Sensor Data Assurance for Embedded Systems**

TinyFDI is an early-stage research project aiming to bring model-based fault detection and isolation (FDI) to resource-constrained embedded and connected sensor systems. Its long-term vision is an open-source design and deployment framework that combines analytical redundancy, target-aware implementation and interoperable sensor data assurance.

## Motivation

Connected devices rely on sensor measurements for monitoring, decision-making and control. Reliable and secure communication does not, by itself, establish whether a measurement is physically plausible or consistent with other measurements. Local model-based diagnosis can complement communication security by identifying inconsistencies before sensor data are consumed by applications or transmitted to other devices.

Deploying such methods on microcontrollers requires consideration of numerical accuracy, computational effort and memory requirements. TinyFDI aims to make these trade-offs explicit throughout the design and deployment process.

## Project Vision

TinyFDI provides an embedded diagnostic runtime for connected embedded systems. It introduces two complementary functional layers: a Sensor Diagnostics Layer and a Sensor Data Assurance Layer.

The Sensor Diagnostics Layer enables resource-efficient fault detection, isolation, and compensation directly on embedded devices. The Sensor Data Assurance Layer provides a unified interface to transfer sensor data and its metainformation such as diagnostic information, validity status, and data quality metadata for local and distributed applications.

The long-term goal is to establish an open, reusable, and hardware-portable middleware for trustworthy sensor data in IoT networks.

![Layer](OverviewLayer.svg)

*Proposed architecture; the general-purpose framework and assurance interfaces are not yet implemented.*

The planned design workflow will investigate residual generator selection, numerical representations and target-specific implementations. The embedded runtime will execute selected diagnostic algorithms, evaluate residuals and provide diagnostic information to applications. Fault compensation and virtual sensors are possible extensions where sufficient analytical redundancy exists.

### Sensor Data Assurance

The planned Sensor Data Assurance Layer will expose measurements together with diagnostic metadata, such as validity status, detected inconsistencies, fault hypotheses and whether a value has been reconstructed or substituted. A common data representation, with JSON serialization and optional MQTT transport, is envisioned to support interoperability between embedded devices and downstream applications.

Diagnostic metadata should describe the available evidence and its limitations; it is not a guarantee of measurement correctness or a replacement for communication security.

## Current development status

The initial repository contains a working embedded benchmark, not a finished TinyFDI framework. The benchmark provides standalone C implementations of model-based residual generators, reference datasets, automated host and emulated-target validation, and an instruction-count comparison.

The general-purpose runtime, automated embedded code generation, fault isolation logic, Sensor Data Assurance Layer and IoT integration remain planned work.

## Initial benchmark: Three-Tank system

The first benchmark is based on the Three-Tank reference model of the [Fault Diagnosis Toolbox](https://github.com/faultdiagnosistoolbox/faultdiagnosistoolbox). It compares integral and derivative causality for the same minimally structurally overdetermined (MSO) equation set, using three numerical representations: float64, float32 and signed Q12.20 fixed point.

The target is an ARM Cortex-M4F (STM32F407), running Zephyr OS in Renode. The following results are for 1,000 samples of the `fV1_noise` scenario, using Renode 1.17.1 and Zephyr 4.3.0.

| Causality | Representation | Instructions/sample | Reduction vs. same-causality float64 |
|---|---|---:|---:|
| Integral | float64 | 674.979 | — |
| Integral | float32 | 33.006 | 95.11% |
| Integral | Q12.20 | 480.888 | 28.76% |
| Derivative | float64 | 1745.847 | — |
| Derivative | float32 | 31.007 | 98.22% |
| Derivative | Q12.20 | 522.869 | 70.05% |

![Dynamic instruction counts per sample](benchmarks/three_tank/instruction_counts.svg)

In this configuration, float32 achieves the lowest dynamic instruction counts for both causalities. The Cortex-M4F hardware supports single-precision floating-point arithmetic, whereas double-precision arithmetic requires software support. The fixed-point baseline includes rounding, saturation and arithmetic checks with 64-bit intermediates. These results do not establish that one representation is universally preferable.

The experiment motivates the joint consideration of residual structure, numerical representation, numerical accuracy and target architecture. Instruction counts are not execution times, energy measurements or evidence of fault detection performance.

See the [Three-Tank benchmark documentation](benchmarks/three_tank/README.md) and [raw comparison results](benchmarks/three_tank/results/comparison.csv) for methodology, numerical errors and reproduction instructions.

## Getting started

The reference environment uses Ubuntu 24.04 under WSL2, Zephyr 4.3.0, Zephyr SDK 0.17.4 and Renode 1.17.1 (official release). Dependency versions are recorded in [`setup/versions.env`](setup/versions.env).

From the repository root, with the reference dependencies installed:

```bash
bash benchmarks/three_tank/run_benchmark.sh
```

An experimental dependency installer is also provided:

```bash
bash setup/install_dependencies.sh
```

The benchmark runner has been successfully tested in the existing reference environment. The installer has not yet been validated in a clean environment and may require adjustments. See the benchmark documentation for details.

## Research and development roadmap

- Automated standalone embedded code generation from model-based residual descriptions.
- Target-aware numerical representation and implementation optimization.
- Resource-aware residual generator selection and evaluation.
- Embedded runtime for fault detection and isolation.
- Open Sensor Data Assurance Interface and optional fault compensation.
- Integration with open IoT infrastructures and evaluation on additional sensor systems.

## Research and contributions

TinyFDI is intended as a research platform for resource-aware fault diagnosis and trustworthy embedded sensor systems. Reproduction reports, technical feedback and suggestions for additional benchmark cases are welcome.

## Acknowledgements and licensing

The initial benchmark builds on the Three-Tank model and residual generation workflow of the [Fault Diagnosis Toolbox](https://github.com/faultdiagnosistoolbox/faultdiagnosistoolbox), version 0.12.6. Zephyr, Renode and Robot Framework are separate upstream projects.

