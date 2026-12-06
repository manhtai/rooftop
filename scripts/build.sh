#!/usr/bin/env bash
# Rebuild the project: scene -> frame analysis -> renders -> web model.
# Usage: scripts/build.sh [scene|analysis|resize|renders|web|all] [render names...]
#   analysis  screening check of the steel frame (FreeCAD + CalculiX), writes analysis/
#   resize    re-size the steel by the screening check, write scripts/steel_sizes.json,
#             then rebuild scene, re-check, renders and web model
# Set BLENDER / FREECAD to override the binary paths.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
FREECAD="${FREECAD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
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

analyse() {
  local log; log="$(mktemp)"
  if ! ROOFTOP_ROOT="$ROOT" FRAME_RESIZE="$1" "$FREECAD" "$ROOT/scripts/frame_analysis.py" >"$log" 2>&1 || ! grep -q "ANALYSED OK" "$log"; then
    grep -vE "^(FreeCAD|\(C\)|FreeCAD is free)" "$log" | tail -25 >&2
    rm -f "$log"; echo "FAILED: frame analysis" >&2; exit 1
  fi
  grep -E "^GROUP|ANALYSED OK" "$log" || true
  rm -f "$log"
}

case "$STEP" in scene|analysis|resize|renders|web|all) ;; *) echo "unknown step: $STEP (use scene, analysis, resize, renders, web or all)" >&2; exit 2 ;; esac
if [[ "$STEP" == resize ]]; then analyse 1; STEP=all; fi
if [[ "$STEP" == scene || "$STEP" == all ]]; then run -b --factory-startup -P "$ROOT/scripts/build_scene.py" -- "$ROOT"; fi
if [[ "$STEP" == analysis || "$STEP" == all ]]; then analyse 0; fi
if [[ "$STEP" == renders || "$STEP" == all ]]; then run -b "$ROOT/blend/rooftop-office.blend" -P "$ROOT/scripts/render_views.py" -- "$ROOT" "$@"; fi
if [[ "$STEP" == web || "$STEP" == all ]]; then run -b "$ROOT/blend/rooftop-office.blend" -P "$ROOT/scripts/export_web.py" -- "$ROOT"; fi
