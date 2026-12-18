#!/bin/sh
# preview.sh NAME ID|TEXT:... (up to 5): show those messages' English in MAME, in the How to Play slots.
# -> work/neogeo/qa/NAME/ (snapshots) and work/neogeo/qa/NAME.png (each distinct text box, 2x)
set -e
cd "$(dirname "$0")/.."
name=$1; shift
python -X utf8 neogeo/ngtext.py preview "$@"
D=work/neogeo/qa/$name
rm -rf "$D"; mkdir -p "$D"
PLAY_INPUTS="1500:AUDIO_COIN/Coin 1:8,1700:edge:joy:START/1 Player Start:8" SHOT_EVERY=10 SHOT_FROM=1850 \
  SHOT_END=${PREVIEW_END:-3300} tools/mame/mame.exe lastblad -rompath "build/neogeo/preview;rom" -video none \
  -sound none -nothrottle -skip_gameinfo -snapshot_directory "$D" -autoboot_script neogeo/lua/play.lua \
  > "$D.log" 2>&1
python neogeo/boxsheet.py "$D" "$D.png"
