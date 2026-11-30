
#!/usr/bin/env bash

set -euo pipefail

# Repository and benchmark directories
BENCHMARK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$BENCHMARK_DIR/../.." && pwd)"

# Load pinned software versions
source "$REPO_DIR/setup/versions.env"

# External dependencies
ZEPHYR_WORKSPACE="${ZEPHYR_WORKSPACE:-$HOME/workspace/zephyrproject}"
ZEPHYR_VENV="${ZEPHYR_VENV:-$HOME/workspace/.venv}"
ZEPHYR_SDK_INSTALL_DIR="${ZEPHYR_SDK_INSTALL_DIR:-$HOME/zephyr-sdk-$ZEPHYR_SDK_VERSION}"

RENODE_DIR="${RENODE_DIR:-$HOME/tools/renode}"
RENODE_VENV="${RENODE_VENV:-$HOME/tools/renode-venv}"

SCENARIO="fV1_noise"

echo "========================================"
echo "TinyFDI Three-Tank Benchmark"
echo "========================================"
echo "Scenario: $SCENARIO"
echo "Board:    $BOARD"
echo "Zephyr:   $ZEPHYR_VERSION"
echo "Renode:   $RENODE_VERSION"
echo "========================================"

# Check dependencies
for dir in \
    "$ZEPHYR_WORKSPACE" \
    "$ZEPHYR_VENV" \
    "$ZEPHYR_SDK_INSTALL_DIR" \
    "$RENODE_DIR" \
    "$RENODE_VENV"
do
    if [[ ! -d "$dir" ]]; then
        echo "ERROR: Missing dependency: $dir"
        echo "Run setup/install_dependencies.sh first."
        exit 1
    fi
done

# ----------------------------------------
# Step 1: Prepare benchmark data
# ----------------------------------------

echo ""
echo "[1/4] Preparing benchmark data"

(
    cd "$BENCHMARK_DIR"

    "$RENODE_VENV/bin/python" \
        scripts/prepare.py --scenario "$SCENARIO"
)

# ----------------------------------------
# Step 2: Build Zephyr application
# ----------------------------------------

echo ""
echo "[2/4] Building Zephyr application"

(
    export PATH="$ZEPHYR_VENV/bin:$PATH"

    export ZEPHYR_SDK_INSTALL_DIR
    export ZEPHYR_TOOLCHAIN_VARIANT=zephyr

    cd "$ZEPHYR_WORKSPACE"

    "$ZEPHYR_VENV/bin/west" build -p always \
        -b "$BOARD" \
        -d "$BENCHMARK_DIR/build" \
        "$BENCHMARK_DIR"
)

# ----------------------------------------
# Step 3: Run Renode benchmark
# ----------------------------------------

echo ""
echo "[3/4] Running Renode benchmark"

(
    export PATH="$RENODE_VENV/bin:$RENODE_DIR:$PATH"

    cd "$BENCHMARK_DIR"

    renode-test --show-log tests/benchmark.robot
)

# ----------------------------------------
# Step 4: Compare benchmark results
# ----------------------------------------

echo ""
echo "[4/4] Comparing implementations"

(
    cd "$BENCHMARK_DIR"

    "$RENODE_VENV/bin/python" scripts/compare.py
)

echo ""
echo "========================================"
echo "TinyFDI benchmark completed successfully"
echo "========================================"
echo "Results:"
echo "$BENCHMARK_DIR/results/comparison.csv"
echo "========================================"
