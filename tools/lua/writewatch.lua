-- Log the code that writes a RAM range: frame, pc, ra and argument registers (finds a decoder from its output
-- buffer). Needs --debugger; start from a savestate near the scene.
--   emu.py CUE --out work/qa/ww --debugger --script tools/lua/writewatch.lua --state-in S --frames 200
--     --var "WW_FROM=0x801AE754" --var "WW_TO=0x801AE763" [--var "WW_MAX=200"]
local MAX = WW_MAX or 200
local n = 0
L.on_write(WW_FROM, WW_TO, function(addr)
  if n >= MAX then return end
  n = n + 1
  local r = PCSX.getRegisters().GPR.n
  L.log(string.format("f%d w%08X pc=%08X ra=%08X a0=%08X a1=%08X a2=%08X a3=%08X s0=%08X s1=%08X s2=%08X s3=%08X",
    L.frame, addr % 2^32, L.pc() % 2^32, r.ra % 2^32, r.a0 % 2^32, r.a1 % 2^32, r.a2 % 2^32, r.a3 % 2^32,
    r.s0 % 2^32, r.s1 % 2^32, r.s2 % 2^32, r.s3 % 2^32))
end)
