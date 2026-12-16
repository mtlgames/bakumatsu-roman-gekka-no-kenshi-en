-- Page shots for the text tour (tools/tour.py): one shot per distinct page the text interpreter lays out.
-- Load after tools/debug/warp.lua. The interpreter's cell grid is $s6+0x14EC = 0x80072D7C (docs/re/text.md):
-- u16 header then up to 256 u16 cells, 0x14 = clear. A page counts once the grid has been non-empty and unchanged
-- for PS_STABLE frames; it is shot as page_<k>.png and logged "PAGE k frame n sig s".
-- Vars: PS_NTH (start at the nth rising edge of SCENE_FLAG == SCENE_VAL; default 1), PS_STABLE (default 8),
-- PS_MAX (stop after this many pages; default 12), PS_AFTER (stop this many frames after the first page; default
-- 3000), PS_CYCLE=1 (string viewer: stop when a page already shot comes round again), PS_ID (logged as "TEXT <id>"
-- with the first page, for textcover).
local m = PCSX.getMemPtr()
local GRID = 0x72D7C
local nth, stable_n = PS_NTH or 1, PS_STABLE or 8
local maxp, after = PS_MAX or 12, PS_AFTER or 3000
local edges, prev, started = 0, false, (SCENE_FLAG == nil)
local sig, since, shot_sig = nil, 0, nil
local seen, pages, first = {}, 0, nil

-- Which string a page shows: the resident overlays' tables (same lui/addiu offsets as warp.lua's TABLES), and the
-- words in EXE data (0x80060000-0x80080000) that point into a table's strings; a pointer that is new since the
-- last page is the string being shown. Logged "TEXT <table>.<nnn>" (ids as in script/*.json).
local BASE = { g00 = 0xDAB18, g01 = 0x16BD54, g02 = 0xC10E8 }
local NAMES = {
  [0x49] = {"g00", {0xAC, "MSD"}}, [0xAD] = {"g01", {0xAC, "MSD_g01"}},
  [0x4B] = {"g00", {0x110, "TEMP"}}, [0xAF] = {"g01", {0xD4, "TEMP_g01"}},
  [0x7D] = {"g00", {0x70, "MSB"}}, [0x7F] = {"g00", {0xC0, "MSR"}}, [0x7C] = {"g00", {0x6D8, "KGM"}},
  [0x1A] = {"g02", {0xD4, "B00_0"}, {0xFC, "B00_1"}}, [0x1B] = {"g02", {0xD4, "B01_0"}, {0xFC, "B01_1"}},
  [0x1C] = {"g02", {0xD4, "B02_0"}, {0xFC, "B02_1"}}, [0x1D] = {"g02", {0xD4, "B03"}},
  [0x1E] = {"g02", {0xD4, "B04_0"}, {0xFC, "B04_1"}}, [0x1F] = {"g02", {0xD4, "B05"}},
  [0x20] = {"g02", {0xD4, "B06"}}, [0x21] = {"g02", {0xD4, "B07_0"}, {0xFC, "B07_1"}}, [0x25] = {"g02", {0xD4, "B0B"}},
}
local E_OFF = { 0x14C, 0x138, 0xFC, 0x14C, 0xFC, 0xFC, 0xFC, 0x188, 0x188, 0x138, 0x138, 0xFC, 0xFC, 0x14C, 0xC0,
                0xC0, 0xFC, 0xC0, 0xC0 }
local E_NAME = { "E00", "E01", "E02", "E03", "E04", "E05", "E06", "E07", "E08", "E09", "E0A", "E0B", "E0C", "E0D",
                 "E0F", "E10", "E14", "E16", "E1B" }
for i = 1, 19 do NAMES[0x7F + i] = {"g00", {E_OFF[i], E_NAME[i]}} end
local function p32(a) a = a % 0x200000; return m[a] + m[a + 1] * 256 + m[a + 2] * 65536 + m[a + 3] * 16777216 end
local function tables()
  local out = {}
  for g, base in pairs(BASE) do
    local t = NAMES[m[base]]
    if t and t[1] == g then
      for k = 2, #t do
        local lo_off, name = t[k][1], t[k][2]
        local lui = p32(base + lo_off - 4) % 0x10000
        local lo = p32(base + lo_off) % 0x10000
        if lo >= 0x8000 then lo = lo - 0x10000 end
        local tab = lui * 0x10000 + lo
        local cnt = math.floor(p32(tab) / 4)
        if cnt >= 1 and cnt <= 600 then
          out[#out + 1] = { name = name, tab = tab, n = cnt, last = tab + p32(tab + 4 * (cnt - 1)) }
        end
      end
    end
  end
  return out
end
local prev_ptrs = {}
local function shown_ids()
  local ts, ids, now = tables(), {}, {}
  if #ts == 0 then return ids end
  for a = 0x60000, 0x7FFFC, 4 do
    local v = p32(a)
    if v >= 0x80010000 and v < 0x80200000 then
      for _, t in ipairs(ts) do
        if v >= t.tab + 4 * t.n and v < t.last + 600 then
          local key = a .. ":" .. v
          now[key] = true
          if not prev_ptrs[key] then
            for i = t.n - 1, 0, -1 do
              if v >= t.tab + p32(t.tab + 4 * i) then ids[#ids + 1] = string.format("%s.%03d", t.name, i); break end
            end
          end
        end
      end
    end
  end
  prev_ptrs = now
  return ids
end

local function grid_sig()
  local s, nz = 0, 0
  for i = 0, 255 do
    local v = m[GRID + 2 + i * 2] + m[GRID + 3 + i * 2] * 256
    if v ~= 0x14 and v ~= 0 then nz = nz + 1 end
    s = (s * 31 + v) % 1000003
  end
  return s, nz
end

L.on_frame(function(n)
  if not started then
    local on = m[SCENE_FLAG % 0x200000] == SCENE_VAL
    if on and not prev then edges = edges + 1 end
    prev = on
    if edges >= nth then started = true; L.log("PS_START frame " .. n) else return end
  end
  local s, nz = grid_sig()
  if s ~= sig then sig, since = s, 0; return end
  since = since + 1
  if since ~= stable_n or nz == 0 or s == shot_sig then return end
  shot_sig = s
  if PS_CYCLE and seen[s] then L.log("PS_CYCLE frame " .. n); L.stop(); return end
  seen[s] = true
  pages = pages + 1
  first = first or n
  if pages == 1 and PS_ID then L.log("TEXT " .. PS_ID) end
  local ids = PS_ID and {} or shown_ids()
  -- a page with several new pointers is ambiguous (stale words of other tables): it proves none of them
  if #ids == 1 then L.log("TEXT " .. ids[1]) end
  L.log(string.format("PAGE %d frame %d sig %d ids %s", pages, n, s, table.concat(ids, ",")))
  L.shot(string.format("page_%02d.png", pages))  -- the PCSX driver writes .psx; emu.py converts it at exit
  if pages >= maxp then L.stop() end
end)
L.on_frame(function(n)
  if first and n > first + after then L.log("PS_AFTER frame " .. n); L.stop() end
end)
