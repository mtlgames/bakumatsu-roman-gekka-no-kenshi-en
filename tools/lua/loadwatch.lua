-- Log every VRAM upload (libgpu LoadImage's DMA start in the EXE, 0x8005FF88: s1 = RECT*, s2 = source in RAM)
-- with the frame, rect, source and the caller's ra: which code uploads a VRAM rect and from which buffer.
--   emu.py CUE --out work/qa/load --debugger --script tools/lua/loadwatch.lua --state-in S --route-str "..."
-- LW_RECT (--var LW_RECT='{x0,y0,x1,y1}') logs only rects that overlap it; LW_DUMP=true also dumps RAM
-- (load_<n>.bin) at each logged upload, so the source buffer can be read before it is reused. LW_FROM=<frame>
-- skips uploads before that frame; LW_SKIP='16x240' skips uploads of that size (MDEC movie strips).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function u16(a) a = a % 0x200000; return mem[a] + mem[a + 1] * 256 end
local function u32(a) return u16(a) + u16(a + 2) * 65536 end
local n = 0
L.on_exec(0x8005FF88, function()
  local r = PCSX.getRegisters().GPR.n
  local p = r.s1 % 2^32
  local x, y, w, h = u16(p), u16(p + 2), u16(p + 4), u16(p + 6)
  if LW_FROM and L.frame < LW_FROM then return end
  if LW_SKIP and LW_SKIP == string.format("%dx%d", w, h) then return end
  if LW_RECT then
    local q = LW_RECT
    if x + w <= q[1] or x >= q[3] or y + h <= q[2] or y >= q[4] then return end
  end
  n = n + 1
  local ra = u32((r.sp % 2^32) + 0x28)
  L.log(string.format("f%d #%d rect %d,%d %dx%d src=%08X ra=%08X ra2=%08X", L.frame, n, x, y, w, h, r.s2 % 2^32, ra,
    u32((r.sp % 2^32) + 0x30 + 0x14)))
  if LW_DUMP and n <= 40 then L.dump_ram("load_" .. n .. ".bin") end
end)
