-- winquote.lua: play 1P (coin, start, mash A) but stop pressing for WQ_QUIET frames once the opponent's health
-- (u16 0x1006F4) reaches 0, and snapshot every 10 frames while quiet: the win screen and its quote.
-- Env: WQ_END (default 20000), WQ_QUIET (default 1200).
local last = tonumber(os.getenv("WQ_END") or "20000")
local quiet_len = tonumber(os.getenv("WQ_QUIET") or "1200")
local ports = manager.machine.ioport.ports
local coin = ports[":AUDIO_COIN"].fields["Coin 1"]
local start = ports[":edge:joy:START"].fields["1 Player Start"]
local a = ports[":edge:joy:JOY1"].fields["P1 A"]
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local screen = manager.machine.screens[":screen"]
local n, quiet_until, fighting = 0, 0, false
wqsub = emu.add_machine_frame_notifier(function()
  n = n + 1
  coin:set_value((n >= 1500 and n < 1508) and 1 or 0)
  start:set_value((n >= 1700 and n < 1708) and 1 or 0)
  local hp = mem:read_u16(0x1006F4)
  if hp > 0 and hp <= 0x100 then fighting = true end
  if fighting and hp == 0 and n >= quiet_until then
    quiet_until = n + quiet_len
    fighting = false
    print(string.format("f%d opponent down", n))
  end
  local quiet = n < quiet_until
  a:set_value((not quiet and n >= 1900 and n % 20 < 4) and 1 or 0)
  if quiet and n % 10 == 0 then screen:snapshot(string.format("f%06d.png", n)) end
  if n >= last then manager.machine:exit() end
end)
