-- Log every write to GPU DMA (channel 2) registers 0x1F8010A0-0x1F8010A8 (MADR, BCR, CHCR) with the frame, pc, ra
-- and argument registers: finds the code that uploads an image to VRAM (LoadImage) and its source buffer.
--   emu.py CUE --out work/qa/dma --debugger --script tools/lua/dmawatch.lua --state-in S --route-str "..."
-- DMAWATCH_MAX (--var) caps the log lines (default 400).
local MAX = DMAWATCH_MAX or 400
local n = 0
L.on_write(0x1F8010A0, 0x1F8010AB, function(addr)
  if n >= MAX then return end
  n = n + 1
  local r = PCSX.getRegisters().GPR.n
  L.log(string.format("f%d w%08X pc=%08X ra=%08X a0=%08X a1=%08X a2=%08X a3=%08X v0=%08X v1=%08X t0=%08X t1=%08X s0=%08X s1=%08X",
    L.frame, addr % 2^32, L.pc() % 2^32, r.ra % 2^32, r.a0 % 2^32, r.a1 % 2^32, r.a2 % 2^32, r.a3 % 2^32,
    r.v0 % 2^32, r.v1 % 2^32, r.t0 % 2^32, r.t1 % 2^32, r.s0 % 2^32, r.s1 % 2^32))
end)
