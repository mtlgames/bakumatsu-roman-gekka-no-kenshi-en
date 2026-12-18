-- ramdump.lua: with play.lua's inputs, also write main RAM (0x100000-0x10FFFF) to RAM_DIR/r<frame>.bin every
-- RAM_EVERY frames from RAM_FROM to RAM_TO. Load after play.lua: -autoboot_script runs one file, so play.lua
-- dofile()s this one when RAM_DIR is set.
local dir = os.getenv("RAM_DIR")
local every = tonumber(os.getenv("RAM_EVERY") or "30")
local from = tonumber(os.getenv("RAM_FROM") or "0")
local to = tonumber(os.getenv("RAM_TO") or "0")
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local n = 0
ramsub = emu.add_machine_frame_notifier(function()
  n = n + 1
  if n >= from and n <= to and n % every == 0 then
    local f = io.open(string.format("%s/r%06d.bin", dir, n), "wb")
    f:write(mem:read_range(0x100000, 0x10FFFF, 8))
    f:close()
  end
end)
