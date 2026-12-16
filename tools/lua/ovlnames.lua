-- Log the overlay package resident at each archive group's load base whenever one changes (no debugger needed):
-- the 4-char name at base+4 (docs/re/disc.md). Used to map scenes to overlays and as warp scene flags.
--   emu.py CUE --out DIR --script tools/lua/ovlnames.lua [--var OVL_SHOT=1]
local m = PCSX.getMemPtr()
local BASES = { g00 = 0x800DAB18, g01 = 0x8016BD54, g02 = 0x800C10E8, g03 = 0x800BC178, g04 = 0x8009E0C8 }
local ORDER = { "g00", "g01", "g02", "g03", "g04" }
local function name(base)
  local a, s = base % 0x200000, ""
  for i = 4, 7 do
    local c = m[a + i]
    s = s .. ((c >= 0x20 and c < 0x7F) and string.char(c) or ".")
  end
  return s
end
local last = {}
L.on_frame(function(n)
  for _, g in ipairs(ORDER) do
    local s = name(BASES[g])
    if s ~= last[g] then
      last[g] = s
      L.log(string.format("f%d %s %s", n, g, s))
      if OVL_SHOT then L.shot(string.format("ovl_%06d_%s", n, g)) end
    end
  end
end)
