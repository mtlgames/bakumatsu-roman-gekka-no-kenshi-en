-- Fill both fighters' power gauges (RAM pokes only, no debugger), to see the Max-gauge HUD (style badge, "Max"):
--   GP_FROM = f          from frame f on, every frame
--   GP_VAL = 64          gauge value (byte at fighter +0x14D; 64 = full = Max; it reads as the bar's length in px)
-- Fighter structs: P1 *0x80072618, P2 *0x8007261C (docs/re/state.md). Use with warp.lua story_fight NOSTOP=1;
-- PSTYLE='speed' picks Speed style for P1.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function rd32(a) a = a % 0x200000; return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 + mem[a + 3] * 16777216 end
local val = GP_VAL or 64
L.on_frame(function(n)
  if n < (GP_FROM or 0) then return end
  for _, slot in ipairs({0x80072618, 0x8007261C}) do
    local f = rd32(slot)
    if f >= 0x80000000 and f < 0x80200000 then mem[(f + 0x14D) % 0x200000] = val end
  end
  if n == GP_FROM then L.log("f" .. n .. " gauges " .. val) end
end)
