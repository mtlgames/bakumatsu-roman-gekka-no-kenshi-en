-- Peak use of the GPU packet ring (0x8007D810-0x80088C10) and of the stack, to prove RAM the subtitle engine takes is free.
-- Frames where the ring wraps or the game moves it (0x8001E4E8) are skipped: the step says nothing there.
--   emu.py CUE --out DIR --script tools/lua/ringuse.lua
local m = PCSX.getMemPtr()
local function u32(a)
  a = a % 0x200000
  return m[a] + m[a + 1] * 256 + m[a + 2] * 65536 + m[a + 3] * 16777216
end
local PTR, LO, HI = 0x8007D5E4, 0x8007D810, 0x80088C10
local last, peak, low, top = 0, 0, 0x801FFFF0, 0
local moved = false
L.on_frame(function(n)
  local p = u32(PTR)
  local inside = p >= LO and p <= HI
  if inside and last >= LO and last <= HI and p >= last and p - last > peak then
    peak = p - last
    L.log(string.format("f%d ring peak %d bytes a frame", n, peak))
  end
  if inside and p > top then top = p end
  if not inside and not moved and p ~= 0 then
    moved = true
    L.log(string.format("f%d ring moved to %08X", n, p))
  end
  last = p
  local a = 0x801FCF90
  while a < low and u32(a) == 0 do a = a + 4 end
  if a < low then
    low = a
    L.log(string.format("f%d lowest non-zero word above 0x801FCF90: %08X", n, a))
  end
end)
