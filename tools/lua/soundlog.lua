-- Log every sound id the game requests and every XA track it starts, by frame (no debugger: RAM polling, so two
-- requests in one frame log only the last). Ids and the bank / tone table: docs/re/voice.md.
--   emu.py CUE --out DIR --script tools/lua/soundlog.lua [--var SND_SHOT=1]
local ffi = require("ffi")
local m = PCSX.getMemPtr()
local function u8(a) return m[a % 0x200000] end
local function u16(a) return u8(a) + u8(a + 1) * 256 end
local function u32(a) return u16(a) + u16(a + 2) * 65536 end
local LAST = 0x80072D60 -- $s6 + 0x14D0: the id of the last sound request
local XSTATE, XTRACK = 0x80066F74, 0x80089B5C -- 0 stopped, 1 playing, 2 paused; pointer into the track table
local TAB = 0x8006D54C -- [tone, bank] per id
local last, lastx = -1, ""
L.on_frame(function(n)
  local id = u32(LAST)
  if id ~= last then
    last = id
    if id < 0x6A0 then
      L.log(string.format("f%d snd %03X bank %02X tone %02X", n, id, u8(TAB + id * 2 + 1), u8(TAB + id * 2)))
      if SND_SHOT then L.shot(string.format("snd_%06d_%03X.png", n, id)) end
    end
  end
  local p = u32(XTRACK)
  local x = string.format("%d track %d", u8(XSTATE), p >= 0x80066F78 and (p - 0x80066F78) / 12 or -1)
  if x ~= lastx then
    lastx = x
    L.log(string.format("f%d xa state %s", n, x))
  end
end)
