#!/bin/sh
# The whole web build, in order: the export, its second file, the patches to the engine's page code. Into build/ unless told.
#   sh tools/export_web.sh [folder, full path]
set -e
HERE="$(cd "$(dirname "$0")/.." && pwd -W 2>/dev/null || pwd)"; OUT="${1:-$HERE/build}"
G="${GODOT:-/c/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe}"
mkdir -p "$OUT"
"$G" --headless --path "$HERE" --audio-driver Dummy --export-release "Web" "$OUT/index.html" </dev/null 2>&1 | grep -E "ERROR|SCRIPT" || true
"$G" --headless --path "$HERE" --audio-driver Dummy -s res://tools/pack_later.gd -- "$OUT/index.later.pck" </dev/null 2>&1 | grep -E "LATER|NOT LEFT|ERROR"
node "$HERE/tools/patch_web_gl.js" "$OUT/index.js"
node "$HERE/tools/patch_web_gl.js" "$OUT/index.js" --check
[ "$OUT" = "$HERE/build" ] || cp "$HERE"/build/loading_totem.* "$OUT/"
ls -l "$OUT"
