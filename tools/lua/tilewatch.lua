-- Log calls of the EXE tile decoder 0x80020FD4 (a0 = 128-byte 16x16 4bpp tile out, a1 = tile-set base: u32 per
-- tile, a2 = tile index, t2 = decoder tables) from frame TW_FROM (--var, default 0); TW_MAX lines (default 300).
-- TW_DUMP=true dumps RAM (tile_<n>.bin) at the first call of each new a1, so the tile set can be cut out.
local from, max = TW_FROM or 0, TW_MAX or 300
local n, seen, nd = 0, {}, 0
L.on_exec(0x80020FD4, function()
  if L.frame < from or n >= max then return end
  n = n + 1
  local r = PCSX.getRegisters().GPR.n
  local a1 = r.a1 % 2^32
  local ra = r.ra % 2^32
  L.log(string.format("f%d a0=%08X a1=%08X a2=%d t2=%08X ra=%08X", L.frame, r.a0 % 2^32, a1, r.a2 % 2^32, r.t2 % 2^32, ra))
  if TW_DUMP and not seen[a1] and nd < 20 then
    seen[a1] = true; nd = nd + 1
    L.dump_ram("tile_" .. string.format("%08X", a1) .. ".bin")
  end
end)
