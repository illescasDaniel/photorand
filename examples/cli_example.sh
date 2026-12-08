#!/usr/bin/env bash
set -euo pipefail

# Default generation is OS-backed; extraction/deterministic mode remain research tools.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
IMAGE_PATH="$PROJECT_ROOT/tests/data/DSC02111.ARW"

python3 -m photorand extract hex --from "$IMAGE_PATH"
python3 -m photorand generate bytes --from "$IMAGE_PATH" -l 32
python3 -m photorand generate string --from "$IMAGE_PATH" -l 20 --charset alpha
