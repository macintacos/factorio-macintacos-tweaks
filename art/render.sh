#!/bin/bash
# Re-renders the sprites. Takes about seven minutes. Needs uv; Blender comes from PyPI.
#   art/render.sh             everything
#   art/render.sh gauge       only the level gauge, about two minutes
#   art/render.sh outfall     only the offshore outfall
# Set WORK to keep the rendered frames in a folder of your choice.
set -euo pipefail
cd "$(dirname "$0")"
what=${1:-all}
case $what in all | outfall | gauge) ;; *) echo "Unknown addition: $what" >&2; exit 1 ;; esac
work=${WORK:-$(mktemp -d)}
[ -d "$work/venv" ] || uv venv -q --python 3.11 "$work/venv"
uv pip install -q --python "$work/venv/bin/python" 'bpy==4.5.*' pillow numpy scipy
python=$work/venv/bin/python

blender() {
  local model=$1; shift
  nice "$python" "$model.py" -- "$@" >>"$work/render.log" 2>&1
}
finish() { for job in "${jobs[@]}"; do wait "$job"; done; }

if [ "$what" != gauge ]; then
  mkdir -p "$work"/{render/rem,render/icon,fluid}
  jobs=()
  for d in north east south west; do
    common=(--out "$work/render" --dirs "$d" --px 128)
    (
      blender outfall "${common[@]}" --threads 2 --samples 48 --passes body,shadow,contact,led,lit
      blender outfall "${common[@]}" --threads 2 --samples 16 --passes moving --frames all
    ) & jobs+=($!)
    blender outfall "${common[@]}" --threads 2 --samples 10 --passes fluid,gloss --frames all & jobs+=($!)
    "$python" fluid.py "$d" "$work/fluid" all & jobs+=($!)
  done
  blender outfall --out "$work/render/rem" --dirs north --px 128 --samples 40 --wreck --passes main,shadow,contact --threads 2 & jobs+=($!)
  blender outfall --out "$work/render/icon" --dirs north --px 256 --samples 20 --icon --angle 148 --pitch 50 --passes body,moving,fluid,gloss --threads 2 & jobs+=($!)
  "$python" fluid.py icon:148:50 "$work/render/icon" 8 & jobs+=($!)
  finish
  "$python" pack.py "$work/render" "$work/fluid" ..
fi

if [ "$what" != outfall ]; then
  mkdir -p "$work"/gauge/{rem,icon}
  jobs=()
  for d in north east; do
    blender gauge --out "$work/gauge" --dirs "$d" --px 128 --samples 48 --threads 4 --passes body,shadow,contact,slider,tag,rowlit,bulblit & jobs+=($!)
  done
  for d in north east; do
    blender gauge --out "$work/gauge/rem" --dirs "$d" --px 128 --samples 32 --wreck --passes main,contact --threads 2 & jobs+=($!)
  done
  blender gauge --out "$work/gauge/icon" --dirs north --px 256 --samples 20 --icon --angle 322 --pitch 52 --passes body,iconlit --threads 3 & jobs+=($!)
  finish
  "$python" pack_gauge.py "$work/gauge" ..
  "$python" gauge_icons.py ../mods/mac-level-gauge/graphics
fi
echo "Sprites updated. Working files are in $work"
