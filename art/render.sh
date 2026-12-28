#!/bin/bash
# Re-renders every sprite. Takes about ten minutes. Needs uv; Blender comes from PyPI.
set -euo pipefail
cd "$(dirname "$0")"
work=${1:-$(mktemp -d)}
[ -d "$work/venv" ] || uv venv -q --python 3.11 "$work/venv"
uv pip install -q --python "$work/venv/bin/python" 'bpy==4.5.*' pillow numpy scipy
python=$work/venv/bin/python
mkdir -p "$work"/{render/rem,render/icon,fluid}

declare -A wheel=([north]="-.42,-1.25,.42,-.35" [east]="-.42,-1.25,.46,-.35" [south]="-.42,-1.2,.42,-.30" [west]="-.46,-1.25,.42,-.35")
blender() { "$python" outfall.py -- --px 256 --threads 3 "$@" >>"$work/render.log" 2>&1; }
for d in north east south west; do
  (
    blender --out "$work/render" --samples 48 --passes body,shadow,glass --dirs $d --border=-2,-2.4,2.2,2.4
    blender --out "$work/render" --samples 32 --passes wheel --frames all --dirs $d --border="${wheel[$d]}"
    "$python" fluid.py $d "$work/fluid" all
  ) &
done
wait
blender --out "$work/render/rem" --samples 40 --passes remnant --dirs north --border=-2,-2.2,2,1.6 &
blender --out "$work/render/rem" --samples 40 --passes rshadow --dirs north --border=-2,-2.2,2,1.6 &
blender --out "$work/render/icon" --samples 64 --passes main,glass --dirs north --angle 225 &
"$python" fluid.py icon "$work/fluid" 8 &
wait
"$python" pack.py "$work/render" "$work/fluid" ..
echo "Sprites updated. Working files are in $work"
