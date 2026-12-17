-- Force the two fighters of a match, for characters the select screen hides (docs/re/state.md: character ids).
--   emu.py CUE --out DIR --script tools/debug/warp.lua --var "SCENE='story_fight'" --script tools/lua/forcechar.lua
--     --var FC1=0x14 --var FC2=0x16 [--var FC_FROM=4900]
-- Writes the ids every frame from FC_FROM until the fighters' sample banks are loaded (slots 2 and 3 at 0x80098BE0),
-- and logs every change of the slots and of the ids the game itself put there.
local m = PCSX.getMemPtr()
local IDS = { 0x7503C, 0x75046 } -- $s6 + 0x37AC, + 0x37B6
local SLOTS = 0x98BE0
local want, last, done = { FC1, FC2 }, "", false
L.on_frame(function(n)
  local s = {}
  for i = 0, 3 do s[#s + 1] = string.format("%02X", m[SLOTS + i]) end
  s = string.format("slots %s ids %02X %02X", table.concat(s, " "), m[IDS[1]], m[IDS[2]])
  if s ~= last then
    last = s
    L.log(string.format("f%d %s", n, s))
  end
  if m[SLOTS + 2] < 0x13 and n > (FC_FROM or 4900) then done = true end
  if n >= (FC_FROM or 4900) and not done then
    for i, a in ipairs(IDS) do
      if want[i] then m[a], m[a + 1] = want[i], 0 end
    end
  end
end)
