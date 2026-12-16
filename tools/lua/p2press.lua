-- Press player 2's pad (2P-only screens: VS-mode handicap / stage select), alongside the route on pad 1.
--   --var "P2='600 start;700 circle;800 circle'"   frame key[+key] pairs, each held 4 frames
-- Pad 2 = PCSX.SIO0.slots[2].pads[1]. Frames count like L.frame (from the state load when --state-in is used).
local B = PCSX.CONSTS.PAD.BUTTON
local KEYS = { cross = B.CROSS, circle = B.CIRCLE, square = B.SQUARE, triangle = B.TRIANGLE, start = B.START,
               select = B.SELECT, up = B.UP, down = B.DOWN, left = B.LEFT, right = B.RIGHT, l1 = B.L1, r1 = B.R1 }
PCSX.settings.pads[2].Connected = true  -- PCSX-Redux ships pad 2 unplugged (settings.pads[2].Connected = false)
local pad = PCSX.SIO0.slots[2].pads[1]
local events = {}
for f, keys in (P2 or ""):gmatch("(%d+)%s+([%w+]+)") do events[#events + 1] = { tonumber(f), keys } end
L.on_frame(function(n)
  for _, e in ipairs(events) do
    for k in e[2]:gmatch("[^+]+") do
      if n == e[1] then pad.setOverride(KEYS[k]) elseif n == e[1] + 4 then pad.clearOverride(KEYS[k]) end
    end
  end
end)
