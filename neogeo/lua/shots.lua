-- shots.lua: snapshot the screen every SHOT_EVERY frames until frame SHOT_END, then quit (MAME -autoboot_script).
-- Settings come from environment variables: SHOT_EVERY (default 60), SHOT_END (default 3600), SHOT_FROM (0).
local every = tonumber(os.getenv("SHOT_EVERY") or "60")
local last = tonumber(os.getenv("SHOT_END") or "3600")
local from = tonumber(os.getenv("SHOT_FROM") or "0")
local n = 0
local screen = manager.machine.screens[":screen"]
sub = emu.add_machine_frame_notifier(function()
  n = n + 1
  if n >= from and n % every == 0 then
    screen:snapshot(string.format("f%06d.png", n))
  end
  if n >= last then manager.machine:exit() end
end)
