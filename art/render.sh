#!/bin/bash
# Re-renders every sprite. Takes about ten minutes. Needs uv; Blender comes from PyPI.
set -euo pipefail
cd "$(dirname "$0")"
work=${1:-$(mktemp -d)}
[ -d "$work/venv" ] || uv venv -q --python 3.11 "$work/venv"
uv pip install -q --python "$work/venv/bin/python" 'bpy==4.5.*' pillow numpy scipy
python=$work/venv/bin/python
mkdir -p "$work"/{render/rem,render/icon,fluid}

blender() { "$python" outfall.py -- --px 256 --threads 3 "$@" >>"$work/render.log" 2>&1; }
for d in north east south west; do
  (
    blender --out "$work/render" --dirs $d --samples 28 --passes body,shadow,contact,glass --border=-1.5,-2,1.8,1.9
    blender --out "$work/render" --dirs $d --samples 14 --passes moving --frames all
    "$python" fluid.py $d "$work/fluid" all
  ) &
done
blender --out "$work/render/rem" --dirs north --samples 28 --wreck --passes main,shadow,contact &
blender --out "$work/render/icon" --dirs north --samples 28 --icon --angle 214 --pitch 28 --passes main,glass &
"$python" fluid.py icon:214:28 "$work/fluid" 8 &
wait
"$python" pack.py "$work/render" "$work/fluid" ..
echo "Sprites updated. Working files are in $work"
