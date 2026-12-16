-- Log calls of the EXE one-tile wrapper 0x80020F4C (a0 = 128-byte tile out, a1 = tile set, a2 = tile index,
-- 0 = blank tile) with its caller (ra) and s5 (the u16 index list the caller walks): which list lays out a tile
-- strip (docs/re/graphics.md "Compressed tile sets"). TC_SET (--var TC_SET=0x80142960) keeps one set only;
-- TC_DUMP=true dumps RAM once, at the first logged call (tc_<frame>.bin).
local n, dumped = 0, false
L.on_exec(0x80020F4C, function()
  local r = PCSX.getRegisters().GPR.n
  local a1 = r.a1 % 2^32
  if TC_SET and a1 ~= TC_SET then return end
  n = n + 1
  if n > (TC_MAX or 400) then return end
  L.log(string.format("f%d a0=%08X a1=%08X a2=%d ra=%08X s5=%08X s0=%08X", L.frame, r.a0 % 2^32, a1, r.a2 % 2^32,
    r.ra % 2^32, r.s5 % 2^32, r.s0 % 2^32))
  if TC_DUMP and not dumped then dumped = true; L.dump_ram("tc_" .. L.frame .. ".bin") end
end)
