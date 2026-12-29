#!/bin/sh
# The loading screen's totem: renders one full turn (60 pictures) and packs them 10 across, 6 down into
# build/loading_totem.avif, and .webp for browsers without AVIF (web/shell.html picks). Not named index.*, so an
# export leaves them alone.
#   sh tools/make_loading_sheet.sh <scratch folder, full path> [a|b|c|d]
set -e
OUT="$1"; WHO="${2:-b}"
HERE="$(cd "$(dirname "$0")/.." && pwd -W 2>/dev/null || pwd)"
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 4.3/blender.exe}"
FF="${FFMPEG:-/c/Projects/scareathon/trailer/node_modules/ffmpeg-static/ffmpeg.exe}"
mkdir -p "$OUT"
"$B" -b "$HERE/tools/totems.blend" --python "$HERE/tools/render_loading_totem.py" -- "$OUT/turn" "$WHO" 60 720 64
"$FF" -v error -y -i "$OUT/turn/f%03d.png" -vf "tile=10x6" -frames:v 1 "$OUT/sheet.png"
"$FF" -v error -y -i "$OUT/sheet.png" -filter_complex "[0]format=rgba,split[a][b];[b]alphaextract[al];[a]format=yuv420p[c]" \
  -map "[c]" -map "[al]" -c:v libaom-av1 -crf:v:0 39 -crf:v:1 50 -b:v 0 -cpu-used 2 -still-picture 1 -frames:v 1 "$HERE/build/loading_totem.avif"
"$FF" -v error -y -i "$OUT/sheet.png" -vf scale=1520:-1:flags=lanczos -c:v libwebp -quality 25 -compression_level 6 "$HERE/build/loading_totem.webp"
ls -l "$HERE"/build/loading_totem.*
