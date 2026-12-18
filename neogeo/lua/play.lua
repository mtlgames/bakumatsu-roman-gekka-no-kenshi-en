-- play.lua: scripted inputs, RAM pokes and snapshots for lastblad (MAME -autoboot_script).
-- Environment:
--   PLAY_INPUTS  "frame:PORT/FIELD:hold,..."  e.g. "1500:AUDIO_COIN/Coin 1:6,1600:edge:joy:START/1 Player Start:6"
--                (PORT without the leading colon; hold in frames, default 6)
--   PLAY_REPEAT  "from:to:every:PORT/FIELD"   press a field every N frames in a range (mash), may repeat with ;
--   PLAY_POKES   "from:to:addr:value16,..."    write a u16 to main-CPU RAM every frame in [from, to]
--   SHOT_EVERY, SHOT_FROM, SHOT_END           snapshots f<frame>.png; quit at SHOT_END
--   PLAY_LOG     "addr,addr"                  log u16 values at these addresses every SHOT_EVERY frames
local function split(s, sep)
  local t = {}
  for x in string.gmatch(s or "", "([^" .. sep .. "]+)") do t[#t + 1] = x end
  return t
end

local ports = manager.machine.ioport.ports
local function field(spec)
  local p, f = spec:match("^(.-)/(.+)$")
  local port = ports[":" .. p]
  assert(port, "no port " .. p)
  local fld = port.fields[f]
  assert(fld, "no field " .. f)
  return fld
end

local presses = {}
for _, e in ipairs(split(os.getenv("PLAY_INPUTS"), ",")) do
  local fr, spec, hold = e:match("^(%d+):(.-):?(%d*)$")
  -- the spec itself has colons (edge:joy:START/..): the last :N is the hold only if a / came before it
  local a, b = e:match("^(%d+):(.*)$")
  local s, h = b:match("^(.*/.*):(%d+)$")
  if not s then s, h = b, "6" end
  presses[#presses + 1] = {from = tonumber(a), to = tonumber(a) + tonumber(h), fld = field(s)}
end
for _, e in ipairs(split(os.getenv("PLAY_REPEAT"), ";")) do
  local a, b, ev, s = e:match("^(%d+):(%d+):(%d+):(.*)$")
  local fld = field(s)
  for fr = tonumber(a), tonumber(b), tonumber(ev) do
    presses[#presses + 1] = {from = fr, to = fr + 4, fld = fld}
  end
end
local pokes = {}
for _, e in ipairs(split(os.getenv("PLAY_POKES"), ",")) do
  local a, b, addr, v = e:match("^(%d+):(%d+):(%x+):(%x+)$")
  pokes[#pokes + 1] = {from = tonumber(a), to = tonumber(b), addr = tonumber(addr, 16), v = tonumber(v, 16)}
end
local logs = {}
for _, e in ipairs(split(os.getenv("PLAY_LOG"), ",")) do logs[#logs + 1] = tonumber(e, 16) end

local every = tonumber(os.getenv("SHOT_EVERY") or "60")
local from = tonumber(os.getenv("SHOT_FROM") or "0")
local last = tonumber(os.getenv("SHOT_END") or "3600")
local screen = manager.machine.screens[":screen"]
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local n = 0
sub = emu.add_machine_frame_notifier(function()
  n = n + 1
  local held = {}
  for _, p in ipairs(presses) do
    if n >= p.from and n < p.to then held[p.fld] = true end
  end
  for _, p in ipairs(presses) do p.fld:set_value(held[p.fld] and 1 or 0) end
  for _, p in ipairs(pokes) do
    if n >= p.from and n <= p.to then mem:write_u16(p.addr, p.v) end
  end
  if n >= from and n % every == 0 then
    screen:snapshot(string.format("f%06d.png", n))
    if #logs > 0 then
      local t = {}
      for _, a in ipairs(logs) do t[#t + 1] = string.format("%06x=%04x", a, mem:read_u16(a)) end
      print(string.format("f%d %s", n, table.concat(t, " ")))
    end
  end
  if n >= last then manager.machine:exit() end
end)
local here = debug.getinfo(1, "S").source:match("^@(.*[/\\])") or ""
if os.getenv("RAM_DIR") then dofile(here .. "ramdump.lua") end
if os.getenv("SPILL_TAP") then dofile(here .. "spilltap.lua") end
