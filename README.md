<p align="center">
  <img src="assets/tinyfdi-logo.png"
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

**Resource-Aware Fault Diagnosis and Sensor Data Assurance for Embedded and Connected Systems**

TinyFDI is an early-stage research project aiming to bring model-based fault detection and isolation (FDI) to Internet of Things (IoT) networks. Similar to Tiny Machine Learning (TinyML), TinyFDI focuses on optimizing model-based FDI for resource-constrained embedded systems. It aims to combine resource-efficient sensor diagnostics with a unified Sensor Data Assurance Interface for local and distributed applications.

While cybersecurity mechanisms protect data against unauthorized access and manipulation, they do not necessarily ensure the physical correctness or consistency of sensor measurements. Even securely transmitted data may be affected by sensor faults or measurement errors. TinyFDI aims to address this gap by enabling local model-based fault diagnosis and making diagnostic information available across connected devices. By complementing existing security mechanisms with sensor data assurance, TinyFDI contributes to the development of more trustworthy IoT infrastructures.

## Motivation

Connected devices rely on sensor measurements for monitoring, decision-making, and control. Reliable and secure communication does not, by itself, establish whether a measurement is physically plausible or consistent with other measurements. Local model-based diagnosis can complement communication security by identifying inconsistencies before sensor data are used by applications or transmitted to other devices.

Deploying such methods on microcontrollers requires consideration of numerical accuracy, computational effort, and memory requirements. TinyFDI aims to make these trade-offs explicit throughout the design and deployment process.

## Project Vision

TinyFDI aims to provide an embedded diagnostic runtime for connected embedded systems. The proposed architecture introduces two complementary functional layers: a Sensor Diagnostics Layer and a Sensor Data Assurance Layer.

The Sensor Diagnostics Layer is intended to enable resource-efficient fault detection, isolation, and compensation directly on embedded devices. The Sensor Data Assurance Layer is intended to provide a unified interface for exchanging sensor data together with associated metadata, such as diagnostic information, validity status, and data quality indicators, with local and distributed applications.

The long-term goal is to establish an open, reusable, and hardware-portable middleware for trustworthy sensor data in IoT networks.

<p align="center">
  <img src="OverviewLayer.svg" width="70%" alt="TinyFDI Functional Architecture">
  <br>
  <em>Proposed functional architecture of TinyFDI within intelligent IoT networks.</em>
</p>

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

## Licensing

TinyFDI is released under the MIT License. See [LICENSE](LICENSE) for details.
