
#!/usr/bin/env bash

set -euo pipefail

SETUP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

source "$SETUP_DIR/versions.env"

WORKSPACE="$HOME/workspace"
TOOLS="$HOME/tools"

ZEPHYR_WORKSPACE="$WORKSPACE/zephyrproject"
ZEPHYR_VENV="$WORKSPACE/.venv"

RENODE_DIR="$TOOLS/renode"
RENODE_VENV="$TOOLS/renode-venv"

SDK_DIR="$HOME/zephyr-sdk-$ZEPHYR_SDK_VERSION"

mkdir -p "$WORKSPACE" "$TOOLS"

echo "========================================"
echo "TinyFDI Dependency Installation"
echo "========================================"

# ----------------------------------------
# 1. Ubuntu system dependencies
# ----------------------------------------

sudo apt-get update

sudo apt-get install -y \
    git \
    wget \
    curl \
    cmake \
    ninja-build \
    gperf \
    ccache \
    device-tree-compiler \
    python3-dev \
    python3-pip \
    python3-venv \
    python3-tk \
    build-essential \
    libsdl2-dev \
    libgtk-3-0 \
    libicu74 \
    libssl3t64 \
    xz-utils \
    file

# ----------------------------------------
# 2. Zephyr Python environment
# ----------------------------------------

if [[ ! -d "$ZEPHYR_VENV" ]]; then

    python3 -m venv "$ZEPHYR_VENV"

    "$ZEPHYR_VENV/bin/python" -m pip install \
        -r "$SETUP_DIR/requirements-zephyr.txt"

fi

# ----------------------------------------
# 3. Zephyr workspace
# ----------------------------------------

(
    source "$ZEPHYR_VENV/bin/activate"

    if [[ ! -d "$ZEPHYR_WORKSPACE/.west" ]]; then

        west init \
            -m https://github.com/zephyrproject-rtos/zephyr \
            --mr "$ZEPHYR_VERSION" \
            "$ZEPHYR_WORKSPACE"

        cd "$ZEPHYR_WORKSPACE"

        # Install the modules recorded in the
        # original benchmark environment.

        mapfile -t MODULES < <(
            sed -nE \
                's/^=== running "git rev-parse HEAD" in ([^ ]+) \(.*/\1/p' \
                "$SETUP_DIR/zephyr-module-revisions.txt" \
                | grep -v '^manifest$'
        )

        if [[ ${#MODULES[@]} -eq 0 ]]; then
            echo "No Zephyr modules found."
            exit 1
        fi

        west update "${MODULES[@]}"

        west zephyr-export

    fi

    # Verify Zephyr revision
    ACTUAL_COMMIT="$(git -C \
        "$ZEPHYR_WORKSPACE/zephyr" rev-parse HEAD)"

    if [[ "$ACTUAL_COMMIT" != "$ZEPHYR_COMMIT" ]]; then
        echo "Unexpected Zephyr revision:"
        echo "$ACTUAL_COMMIT"
        exit 1
    fi

    # ------------------------------------
    # 4. Zephyr SDK
    # ------------------------------------

    if [[ ! -d "$SDK_DIR" ]]; then

        cd "$ZEPHYR_WORKSPACE/zephyr"

        west sdk install \
            --version "$ZEPHYR_SDK_VERSION" \
            --toolchains arm-zephyr-eabi \
            --install-dir "$SDK_DIR"

    fi

)

# ----------------------------------------
# 5. Renode stable release
# ----------------------------------------

if [[ ! -d "$RENODE_DIR" ]]; then

    cd "$TOOLS"

    wget -O "$RENODE_ARCHIVE" "$RENODE_URL"

    echo "$RENODE_SHA256  $RENODE_ARCHIVE" \
        | sha256sum -c -

    mkdir -p "$RENODE_DIR"

    tar -xzf "$RENODE_ARCHIVE" \
        -C "$RENODE_DIR" \
        --strip-components=1

fi

# ----------------------------------------
# 6. Renode Python environment
# ----------------------------------------

if [[ ! -d "$RENODE_VENV" ]]; then

    python3 -m venv "$RENODE_VENV"

    "$RENODE_VENV/bin/python" -m pip install \
        -r "$SETUP_DIR/requirements-renode.txt"

fi

# ----------------------------------------
# 7. Verify installation
# ----------------------------------------

echo "========================================"
echo "Installed tools"
echo "========================================"

"$ZEPHYR_VENV/bin/west" --version

"$SDK_DIR/arm-zephyr-eabi/bin/arm-zephyr-eabi-gcc" \
    --version

"$RENODE_DIR/renode" --version

"$RENODE_VENV/bin/robot" --version

echo "========================================"
echo "Dependency installation completed"
echo "========================================"
