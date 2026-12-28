#!/bin/bash
# Re-renders every sprite. Takes a few minutes. Needs uv; Blender comes from PyPI.
set -euo pipefail
cd "$(dirname "$0")"
work=${1:-$(mktemp -d)}
[ -d "$work/venv" ] || uv venv -q --python 3.11 "$work/venv"
uv pip install -q --python "$work/venv/bin/python" 'bpy==4.5.*' pillow numpy scipy
python=$work/venv/bin/python
mkdir -p "$work"/{render/rem,render/icon,fluid}

blender() { "$python" outfall.py -- --threads 3 "$@" >>"$work/render.log" 2>&1; }
for d in north east south west; do
  (
    blender --out "$work/render" --dirs $d --px 128 --samples 40 --passes body,shadow,contact,glass
    blender --out "$work/render" --dirs $d --px 128 --samples 20 --passes moving --frames all
    "$python" fluid.py $d "$work/fluid" all
  ) &
done
blender --out "$work/render/rem" --dirs north --px 128 --samples 40 --wreck --passes main,shadow,contact &
blender --out "$work/render/icon" --dirs north --px 256 --samples 24 --icon --angle 211 --pitch 38 --passes main,glass &
"$python" fluid.py icon:211:38 "$work/fluid" 8 &
wait
"$python" pack.py "$work/render" "$work/fluid" ..
echo "Sprites updated. Working files are in $work"
