#!/usr/bin/env bash
# Rebuild the project: scene -> renders -> web model.
# Usage: scripts/build.sh [scene|renders|web|all] [render names...]
# Set BLENDER to override the Blender binary path.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
STEP="${1:-all}"; shift || true

run() {
  local log; log="$(mktemp)"
  if ! "$BLENDER" "$@" >"$log" 2>&1 || grep -qE "Traceback|crash.txt" "$log"; then
    grep -E "Error|Traceback|line [0-9]+|crash" "$log" | tail -20 >&2
    rm -f "$log"; echo "FAILED: $*" >&2; exit 1
  fi
  grep -E "SAVED OK|EXPORTED|^RENDERED" "$log" | sed "s#$ROOT/##" || true
  rm -f "$log"
}

case "$STEP" in scene|renders|web|all) ;; *) echo "unknown step: $STEP (use scene, renders, web or all)" >&2; exit 2 ;; esac
if [[ "$STEP" == scene || "$STEP" == all ]]; then run -b --factory-startup -P "$ROOT/scripts/build_scene.py" -- "$ROOT"; fi
if [[ "$STEP" == renders || "$STEP" == all ]]; then run -b "$ROOT/blend/rooftop-office.blend" -P "$ROOT/scripts/render_views.py" -- "$ROOT" "$@"; fi
if [[ "$STEP" == web || "$STEP" == all ]]; then run -b "$ROOT/blend/rooftop-office.blend" -P "$ROOT/scripts/export_web.py" -- "$ROOT"; fi
