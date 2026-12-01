<p align="center">
  <img src="assets/logo.png"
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

TinyFDI is an early-stage research project aiming to bring model-based fault detection and isolation (FDI) to Internet of Things (IoT) networks. Similar to Tiny Machine Learning (TinyML), TinyFDI focuses on optimizing model-based FDI for resource-constrained embedded systems. It aims to combine resource-efficient sensor diagnostics with a unified Sensor Data Assurance Interface for local and distributed applications.

While cybersecurity mechanisms protect data against unauthorized access and manipulation, they do not necessarily ensure the physical correctness or consistency of sensor measurements. Even securely transmitted data may be affected by sensor faults or measurement errors. TinyFDI aims to address this gap by enabling local model-based fault diagnosis and making diagnostic information available across connected devices. By complementing existing security mechanisms with sensor data assurance, TinyFDI contributes to the development of more trustworthy IoT infrastructures.

## Project Vision

TinyFDI aims to provide an embedded diagnostic runtime for connected embedded systems. The proposed architecture introduces two complementary functional layers: a Sensor Diagnostics Layer and a Sensor Data Assurance Layer.

The Sensor Diagnostics Layer is intended to enable resource-efficient fault detection, isolation, and compensation directly on embedded devices. The Sensor Data Assurance Layer is intended to provide a unified interface for exchanging sensor data together with associated metadata, such as diagnostic information, validity status, and data quality indicators, with local and distributed applications.

The long-term goal is to establish an open, reusable, and hardware-portable middleware for trustworthy sensor data in IoT networks.

<p align="center">
  <img src="OverviewLayer.svg" width="70%" alt="TinyFDI Functional Architecture">
  <br>
  <em>Proposed functional architecture of TinyFDI within intelligent IoT networks.</em>
</p>

## Roadmap

## Development Roadmap

```mermaid
flowchart LR
    A["01<br/>Research &<br/>Benchmark"] --> B["02<br/>tinyFDI<br/>Core"]
    B --> C["03<br/>Design<br/>Automation"]
    C --> D["04<br/>Embedded<br/>Integration"]
    D --> E["05<br/>Sensor Data<br/>Assurance"]

    style A fill:#d1fae5,stroke:#059669,color:#064e3b
    style B fill:#f3f4f6,stroke:#9ca3af,color:#374151
    style C fill:#f3f4f6,stroke:#9ca3af,color:#374151
    style D fill:#f3f4f6,stroke:#9ca3af,color:#374151
    style E fill:#f3f4f6,stroke:#9ca3af,color:#374151
```

**Status:** 🟢 Completed | ⚪ Planned

| Phase | Key Deliverables | Status |
|---|---|---|
| 01 – Research & Benchmark | Reference models, residual generators, numerical optimization, reproducible benchmarks | 🟢 Completed |
| 02 – tinyFDI Core | Generic embedded C library, residual evaluation, fault detection and isolation | ⚪ Next milestone |
| 03 – Design Automation | System modeling, structural analysis, automated and optimized C code generation | ⚪ Planned |
| 04 – Embedded Integration | Zephyr OS integration, hardware validation, automated testing and fault injection | ⚪ Planned |
| 05 – Sensor Data Assurance | Fault compensation, virtual sensors, data quality assessment, MQTT/JSON interfaces | ⚪ Planned |

## Current Development Status

The initial repository contains a benchmark providing standalone C implementations of model-based residual generators, reference datasets, automated host and emulated-target validation, and instruction-level performance measurements.

The main purpose of this benchmark is to demonstrate the need for resource-aware optimization of model-based FDI. The benchmark serves as a starting point for the development of the TinyFDI framework.

Further information is available in the [Three-Tank benchmark documentation](benchmarks/three_tank/README.md).

## Getting Started

The reference environment uses Ubuntu 24.04 under WSL2, Zephyr 4.3.0, Zephyr SDK 0.17.4, and Renode 1.17.1. Dependency versions are recorded in [`setup/versions.env`](setup/versions.env).

An experimental installation script is provided to set up the required software dependencies. Execute the following command from the repository root:

```bash
bash setup/install_dependencies.sh
```

The installation script has not yet been validated in a clean environment.

Once the dependencies are installed, execute the following command from the repository root to reproduce the benchmark results:

```bash
bash benchmarks/three_tank/run_benchmark.sh
```

## Initial Benchmark Results

As a first step towards resource-efficient embedded fault diagnosis,
different numerical representations (Float64, Float32, and fixed-point
Q12.20) and residual generator causalities were evaluated using a
Three-Tank benchmark on an emulated ARM Cortex-M4F platform with
Zephyr and Renode.

| Numerical representation | Integral causality (instructions/sample) | Derivative causality (instructions/sample) |
|---|---:|---:|
| Float64 (baseline) | 674.98 | 1745.85 |
| **Float32** | **33.01** | **31.01** |
| Fixed-point (Q12.20) | 480.89 | 522.87 |

*Benchmark scenario: `fV1_noise`.*

The Float32 implementations reduce the executed instruction count by
**95.11% for integral causality** and **98.22% for derivative causality**
compared to the Float64 reference implementations.

These initial results highlight the potential of platform-aware
numerical optimization for model-based fault diagnosis on
resource-constrained embedded devices.

The benchmark serves as a foundation for the future development
of TinyFDI's automated optimization and embedded deployment workflow.
