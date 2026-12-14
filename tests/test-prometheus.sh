#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/../scripts/lib.sh"
image=prom/prometheus@sha256:5ce7540c3c00ef4ab0c9d2c995c6a5b9c421f44b4a115d97a2c7af3b1c21cbb0
common=(docker run --rm --network none --memory 128m --cpus 0.25 --cap-drop ALL --security-opt no-new-privileges:true --read-only --tmpfs /tmp:size=64m,mode=1777 --entrypoint /bin/promtool -v "$PROJECT_DIR/configs/prometheus:/validation:ro" -v "$PROJECT_DIR/tests/prometheus-rules.yml:/tests.yml:ro")
"${common[@]}" "$image" check rules /validation/rules/sae.yml
"${common[@]}" "$image" test rules /tests.yml
