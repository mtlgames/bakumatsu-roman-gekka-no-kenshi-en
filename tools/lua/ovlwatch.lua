-- Log every read of the GKK archive index in RAM (0x80088C70, 217 x 8 bytes): which entry is looked up, by which
-- code, with ra/a0-a3, so the overlay loader and its callers (the game-mode dispatcher) can be found.
--   emu.py CUE --out work/qa/ovl --debugger --script tools/lua/ovlwatch.lua --route ...
local BASE = 0x80088C70
local last = {}
L.on_read(BASE, BASE + 217 * 8 - 1, function(addr)
  local r = PCSX.getRegisters().GPR.n
  local e = math.floor((addr - BASE) / 8)
  local key = e .. ":" .. L.frame
  if last[e] and L.frame - last[e] < 30 then return end
  last[e] = L.frame
  L.log(string.format("f%d entry %d (0x%02X) pc=%08X ra=%08X a0=%08X a1=%08X a2=%08X a3=%08X s6=%08X s7=%08X", L.frame, e, e,
    L.pc() % 2^32, r.ra % 2^32, r.a0 % 2^32, r.a1 % 2^32, r.a2 % 2^32, r.a3 % 2^32, r.s6 % 2^32, r.s7 % 2^32))
end)
