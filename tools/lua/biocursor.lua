-- Set the biography select cursor (docs/re/voice.md), for the movies of characters the screen hides (12 Musashi, 13 Kagami).
--   emu.py CUE --out DIR --state-in work/voice/ret.sstate --route-str "60 -; 6 circle; 300 -; 6 circle; ..."
--     --script tools/lua/biocursor.lua --var BIO=12 [--var BIO_FROM=300 --var BIO_TO=365]
-- Writes the cursor byte every frame from BIO_FROM to BIO_TO, so it holds when the confirm press is read.
local m = PCSX.getMemPtr()
local CURSOR = 0x75E20
L.on_frame(function(n)
  if n >= (BIO_FROM or 300) and n <= (BIO_TO or 365) then m[CURSOR] = BIO end
end)
