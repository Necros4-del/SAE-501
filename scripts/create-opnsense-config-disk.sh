#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/lib.sh"
if [[ -d "$PROJECT_DIR/local/tools/mtools/usr/bin" ]]; then export PATH="$PROJECT_DIR/local/tools/mtools/usr/bin:$PATH"; fi
exec python3 "$PROJECT_DIR/scripts/config_disk.py" "$@"
