-- spilltap.lua: log reads of the spill regions (ngtext.py SPILL) with the bank mapped and the reader's PC.
-- dofile'd by play.lua when SPILL_TAP is set. Prints "TAP addr bank pc" once per (addr, bank, pc).
local space = manager.machine.devices[":maincpu"].spaces["program"]
local cpu = manager.machine.devices[":maincpu"]
local bank = manager.machine.memory.banks[":cartridge"]
local seen, count = {}, 0
spill_taps = {}
local regions = {{0x2209FC, 0x2217FF}, {0x222C62, 0x225FFF}, {0x2BF910, 0x2BFFFF}}
if os.getenv("SPILL_TAP") == "table" then regions = {{0x2C0000, 0x2C2A1F}} end  -- sanity: the text table
for i, r in ipairs(regions) do
  spill_taps[i] = space:install_read_tap(r[1], r[2], "spill" .. i, function(offset, data, mask)
    -- bank 2 is mapped when 0x2C0000 holds the text table's first pointer (0x002C2A20)
    local b2 = space:read_u32(0x2C0000) == 0x002C2A20 and "bank2" or "other"
    local key = string.format("%06x %s %06x", offset, b2, cpu.state["PC"].value)
    if not seen[key] and count < 2000 then
      seen[key] = true
      count = count + 1
      print("TAP " .. key)
    end
  end)
end
print("spilltap: watching " .. #regions .. " regions")
