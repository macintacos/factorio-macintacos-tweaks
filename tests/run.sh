#!/bin/bash
# Runs the tests in a headless Factorio with its own mods folder, so your game and saves are left alone.
#   tests/run.sh             base game and Space Age
#   tests/run.sh SAVE.zip    a copy of a save, with your enabled mods
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
game=${FACTORIO:-$HOME/.local/share/Steam/steamapps/common/Factorio}
mods=${FACTORIO_MODS:-$HOME/.factorio/mods}
binary=$game/bin/x64_/factorio
[ -x "$binary" ] || binary=$game/bin/x64/factorio
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/mods"
printf '[path]\nread-data=%s\nwrite-data=%s\n' "$game/data" "$work" >"$work/config.ini"

if [ $# -gt 0 ]; then
  cp "$1" "$work/save.zip"
  for file in "$mods"/*; do ln -s "$file" "$work/mods/"; done
  rm -f "$work/mods/mod-list.json" "$work/mods/mod-settings.dat" "$work/mods/factorio-macintacos-tweaks"
  cp "$mods/mod-list.json" "$work/mods/"
  [ ! -f "$mods/mod-settings.dat" ] || cp "$mods/mod-settings.dat" "$work/mods/"
  arguments=(--test-save "$work/save.zip" --test-arg save)
else
  arguments=(--test-scenario mac-tweaks-tests/empty --test-arg scenario)
fi
ln -s "$repo" "$work/mods/factorio-macintacos-tweaks"
ln -s "$repo/tests/mac-tweaks-tests" "$work/mods/mac-tweaks-tests"

status=0
SteamAppId=427520 "$binary" --config "$work/config.ini" --mod-directory "$work/mods" --disable-audio "${arguments[@]}" \
  >"$work/log" 2>&1 || status=$?
grep -aoE '(FAIL|RESULT) .*' "$work/log" || tail -n 30 "$work/log"
exit $status
