-- Dump VRAM (+ RAM) at the frames listed in DUMP_FRAMES, e.g. --var "DUMP_FRAMES={3150,4500}"
local want = {}
for _, f in ipairs(DUMP_FRAMES or {}) do want[f] = true end
L.on_frame(function(n)
  if want[n] then
    L.dump_ppu("d" .. n)
    L.dump_ram(ROOT .. (DUMP_DIR or "work/dumps/") .. "ram_" .. n .. ".bin")
    L.shot("d" .. n)
    L.log("dumped " .. n)
  end
end)
