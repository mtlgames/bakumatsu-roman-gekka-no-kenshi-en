-- Subtitle engine watch (docs/re/voice.md): is its RAM and VRAM really its own, and which cues does it show?
--   emu.py CUE --out DIR --script tools/lua/subcheck.lua --var "SUBS='build/subs'" [--var SUB_SHOT=1]
-- Logs: the first foreign write into the resident block (code, font and texts never change after boot), the lowest
-- stack word, and every cue change with its source (1 movie, 2 XA, 3 sound). VRAM is checked on cue changes only.
local m = PCSX.getMemPtr()
local function u32(a)
  a = a % 0x200000
  return m[a] + m[a + 1] * 256 + m[a + 2] * 65536 + m[a + 3] * 16777216
end
local sym = {}
for line in io.lines(SUBS .. "/subs.sym") do
  local a, name = line:match("^(%x+)%s+([%w_]+)")
  if a then sym[name] = tonumber(a, 16) end
end
local f = assert(io.open(SUBS .. "/resident.bin", "rb"))
local image = f:read("*a")
f:close()
local BASE = 0x801FCF90
local vars, varsend = sym.vars - BASE, sym.bpe - BASE
local hit, low, cur, up = false, 0x801FFFF0, 0, false
L.on_frame(function(n)
  if not up then
    up = u32(BASE) ~= 0
    return
  end
  if not hit then
    for i = 0, #image - 1 do
      if (i < vars or i >= varsend) and m[BASE % 0x200000 + i] ~= image:byte(i + 1) then
        hit = true
        L.log(string.format("f%d OVERWRITTEN at %08X: %08X", n, BASE + i, u32(BASE + i - i % 4)))
        break
      end
    end
  end
  local a = BASE + #image + 3
  a = a - a % 4
  while a < low and u32(a) == 0 do a = a + 4 end
  if a < low then
    low = a
    L.log(string.format("f%d stack down to %08X", n, a))
  end
  local c = u32(sym.vars + 20)
  if c ~= cur then
    cur = c
    local src, lines = m[(sym.vars + 31) % 0x200000], m[(sym.vars + 32) % 0x200000]
    L.log(string.format("f%d cue %08X source %d lines %d movie %d frame %d", n, c, src, lines,
      m[(sym.vars + 28) % 0x200000], u32(sym.vars)))
    if SUB_SHOT and c ~= 0 then SUB_AT = n + 20 end
  end
  if SUB_AT == n then L.shot(string.format("sub_%06d.png", n)) end
end)
