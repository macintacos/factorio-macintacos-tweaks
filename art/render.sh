#!/bin/bash
# Re-renders every sprite. Takes about five minutes. Needs uv; Blender comes from PyPI.
set -euo pipefail
cd "$(dirname "$0")"
work=${1:-$(mktemp -d)}
[ -d "$work/venv" ] || uv venv -q --python 3.11 "$work/venv"
uv pip install -q --python "$work/venv/bin/python" 'bpy==4.5.*' pillow numpy scipy
python=$work/venv/bin/python
mkdir -p "$work"/{render/rem,render/icon,fluid}

blender() { nice "$python" outfall.py -- "$@" >>"$work/render.log" 2>&1; }
jobs=()
for d in north east south west; do
  common=(--out "$work/render" --dirs "$d" --px 128)
  (
    blender "${common[@]}" --threads 2 --samples 48 --passes body,shadow,contact,led,lit
    blender "${common[@]}" --threads 2 --samples 16 --passes moving --frames all
  ) & jobs+=($!)
  blender "${common[@]}" --threads 2 --samples 10 --passes fluid,gloss --frames all & jobs+=($!)
  "$python" fluid.py "$d" "$work/fluid" all & jobs+=($!)
done
blender --out "$work/render/rem" --dirs north --px 128 --samples 40 --wreck --passes main,shadow,contact --threads 2 & jobs+=($!)
blender --out "$work/render/icon" --dirs north --px 256 --samples 20 --icon --angle 148 --pitch 50 --passes body,moving,fluid,gloss --threads 2 & jobs+=($!)
"$python" fluid.py icon:148:50 "$work/render/icon" 8 & jobs+=($!)
for job in "${jobs[@]}"; do wait "$job"; done
"$python" pack.py "$work/render" "$work/fluid" ..
echo "Sprites updated. Working files are in $work"
