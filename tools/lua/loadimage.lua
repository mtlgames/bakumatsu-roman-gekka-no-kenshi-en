-- Log every LoadImage DMA start (EXE 0x8005FF88: s1 = RECT*, s2 = source; docs/re/graphics.md) with the frame, the
-- VRAM rect, the source address and the caller (ra): which buffer fills a VRAM area, e.g. ending stills drawn
-- straight to the framebuffer. Needs --debugger (exec hook); start from a savestate near the scene.
--   emu.py CUE --out work/qa/li --debugger --script tools/lua/loadimage.lua --state-in S --frames 200
-- LI_MAX (--var) caps the log lines (default 600).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function rd16(a) a = a % 0x200000; return mem[a] + mem[a + 1] * 256 end
local MAX = LI_MAX or 600
local n = 0
L.on_exec(0x8005FF88, function()
  if n >= MAX then return end
  n = n + 1
  local r = PCSX.getRegisters().GPR.n
  local rect = r.s1 % 2^32
  L.log(string.format("f%d rect %d,%d %dx%d src=%08X ra=%08X s0=%08X s3=%08X",
    L.frame, rd16(rect), rd16(rect + 2), rd16(rect + 4), rd16(rect + 6), r.s2 % 2^32, r.ra % 2^32,
    r.s0 % 2^32, r.s3 % 2^32))
end)
