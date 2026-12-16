-- Force round endings in a running fight (RAM pokes only, no debugger), to see the round / win lettering (G13):
--   RP_KO = {f1, f2..}   frames at which P2's HP is set to 0 (a KO for P1; P1 untouched = a perfect round)
--   RP_DKO = {f..}       frames at which both fighters' HP is set to 0 (double KO: draw?)
--   RP_TIME = {f..}      frames at which the round timer 0x80072B7A is set to 1 (time over in a second)
-- Fighter structs: P1 *0x80072618, P2 *0x8007261C, HP u16 at +0x140 (docs/re/state.md).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function rd32(a) a = a % 0x200000; return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 + mem[a + 3] * 16777216 end
local function wr16(a, v) a = a % 0x200000; mem[a] = v % 256; mem[a + 1] = math.floor(v / 256) % 256 end
local function hp0(slot)
  local f = rd32(slot)
  if f >= 0x80000000 and f < 0x80200000 then wr16(f + 0x140, 0) end
end
local function has(t, n) for _, v in ipairs(t or {}) do if v == n then return true end end return false end
L.on_frame(function(n)
  if has(RP_KO, n) then hp0(0x8007261C); L.log("f" .. n .. " KO P2") end
  if has(RP_DKO, n) then hp0(0x80072618); hp0(0x8007261C); L.log("f" .. n .. " double KO") end
  if has(RP_TIME, n) then wr16(0x80072B7A, 1); L.log("f" .. n .. " timer 1") end
end)
