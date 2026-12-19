-- Debug warp for Bakumatsu Roman: Gekka no Kenshi (PS1). From a cold boot, play a short scripted path (menu presses,
-- RAM pokes, waits on the resident overlay) to land on one named scene, then stop SETTLE frames after the scene flag
-- first holds, so the saved state shows the scene's text.
--   emu.py CUE --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='story_00_ending'" --frames 20000 --sheet
-- Scene ids and their flags: tools/debug/scenes.tsv (scene_states.py regen passes SCENE_FLAG/SCENE_VAL).
-- Options (--var NAME=1): GOD (P1 HP pinned), KO (P2 HP 0 in every fight: story fights end at once),
-- NOSTOP (keep running after the flag; for tours), SETTLE=<frames> (override the scene's settle time),
-- VIEW=<n> [VIEW_TAB=2] [VIEW_ID=<overlay id>] (string viewer: the scene's overlay, i.e. the one whose id is the
-- scene flag's value, shows string n in every text slot; see TABLES). A scene named <scene>_v<n> sets VIEW=n.
-- RAM facts used here: docs/re/state.md. No debugger needed (pokes only).

local m = PCSX.getMemPtr()
local function peek(a) return m[a % 0x200000] end
local function poke(a, v) m[a % 0x200000] = v end
local function peek32(a)
  a = a % 0x200000
  return m[a] + m[a + 1] * 256 + m[a + 2] * 65536 + m[a + 3] * 16777216
end
local function poke16(a, v) a = a % 0x200000; m[a] = v % 256; m[a + 1] = math.floor(v / 256) % 256 end

-- docs/re/state.md
local BASE = { g00 = 0x800DAB18, g01 = 0x8016BD54, g02 = 0x800C10E8, g03 = 0x800BC178, g04 = 0x8009E0C8 }
local FIGHTER_PTR = { 0x80072618, 0x8007261C }  -- P1, P2 fighter structs; HP is u16 at +0x140 (0x100 = full)
local STAGE = 0x80072632                       -- story stage counter (u16, 0 = first fight)
local TIMER = 0x80072B7A                       -- round clock, BCD (0x60 at the start of a round)
local END_TABLE = 0x80067CBC                   -- ending index -> GKK entry byte (E00 = 0x49 ..)
local END_INDEX = {                            -- P1 character id -> ending index (EXE table 0x80068634)
  [0] = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13 }

-- Player-select grid: character id -> {row, column} (cursor starts on id 0 at 0,0).
local GRID = { [0] = {0, 0}, [2] = {0, 1}, [5] = {0, 2}, [4] = {0, 3}, [8] = {0, 4}, [1] = {0, 5},
               [3] = {1, 0}, [9] = {1, 1}, [6] = {1, 2}, [7] = {1, 3}, [10] = {1, 4}, [11] = {1, 5} }

-- String viewer (--var VIEW=N [--var VIEW_TAB=2]): while an overlay with a string table is resident, every slot of
-- its offset table points at string N, so whatever line the scene shows next is N, drawn by the game's own box.
-- Per overlay id: the file offset of the addiu that builds each table's address (the lui is the word before it;
-- docs/re/text.md "Insertion"). The build may move a table, never this code, so the address is read from the
-- instruction pair at run time.
local TABLES = {
  [0x49] = {"g00", 0xAC}, [0xAD] = {"g01", 0xAC},                  -- MSD
  [0x4B] = {"g00", 0x110}, [0xAF] = {"g01", 0xD4},                 -- TEMP
  [0x7D] = {"g00", 0x70}, [0x7F] = {"g00", 0xC0}, [0x7C] = {"g00", 0x6D8},  -- MSB MSR KGM
  [0x80] = {"g00", 0x14C}, [0x81] = {"g00", 0x138}, [0x82] = {"g00", 0xFC}, [0x83] = {"g00", 0x14C},
  [0x84] = {"g00", 0xFC}, [0x85] = {"g00", 0xFC}, [0x86] = {"g00", 0xFC}, [0x87] = {"g00", 0x188},
  [0x88] = {"g00", 0x188}, [0x89] = {"g00", 0x138}, [0x8A] = {"g00", 0x138}, [0x8B] = {"g00", 0xFC},
  [0x8C] = {"g00", 0xFC}, [0x8D] = {"g00", 0x14C}, [0x8E] = {"g00", 0xC0}, [0x8F] = {"g00", 0xC0},
  [0x90] = {"g00", 0xFC}, [0x91] = {"g00", 0xC0}, [0x92] = {"g00", 0xC0},          -- E00..E1B
  [0x1A] = {"g02", 0xD4, 0xFC}, [0x1B] = {"g02", 0xD4, 0xFC}, [0x1C] = {"g02", 0xD4, 0xFC},
  [0x1D] = {"g02", 0xD4}, [0x1E] = {"g02", 0xD4, 0xFC}, [0x1F] = {"g02", 0xD4},
  [0x20] = {"g02", 0xD4}, [0x21] = {"g02", 0xD4, 0xFC}, [0x25] = {"g02", 0xD4},  -- B00..B07, B0B
}
local function table_addr(g, lo_off)
  local lui = peek32(BASE[g] + lo_off - 4) % 0x10000
  local lo = peek32(BASE[g] + lo_off) % 0x10000
  if lo >= 0x8000 then lo = lo - 0x10000 end
  return lui * 0x10000 + lo
end
local function poke32(a, v)
  a = a % 0x200000
  for i = 0, 3 do m[a + i] = math.floor(v / 256 ^ i) % 256 end
end
local viewed = {}
local function view_strings()
  for _, g in ipairs({"g00", "g01", "g02"}) do
    local id = peek(BASE[g])
    local t = TABLES[id]
    -- only the scene's own overlay (its flag value, or --var VIEW_ID): rewriting other tables on the way (MSD, the
    -- stage overlays) derailed the story path
    if t and t[1] == g and id == (VIEW_ID or SCENE_VAL) then
      local tab = table_addr(g, t[1 + (VIEW_TAB or 1)])
      local v = viewed[tab]  -- {count, offset of string VIEW}, read once from the pristine table
      if not v or peek32(tab) == v[1] * 4 then  -- first sight, or the overlay was reloaded
        local n = peek32(tab) / 4
        if n >= 1 and n <= 1024 and VIEW < n then
          v = {n, peek32(tab + 4 * VIEW)}
          if not viewed[tab] then L.log(string.format("VIEW %s %08X string %d of %d", g, tab, VIEW, n)) end
          viewed[tab] = v
        else v = nil end
      end
      if v then for i = 0, v[1] - 1 do poke32(tab + 4 * i, v[2]) end end
    end
  end
end

local function fighter_hp(i)
  local p = peek32(FIGHTER_PTR[i])
  if p < 0x80000000 or p >= 0x80200000 then return nil end
  return p + 0x140
end

-- Steps: {"wait", n} | {"press", buttons[, hold]} (then 20 idle frames) | {"poke", addr, val}
--        {"ovl", group, id[, timeout]} (wait until that overlay is resident) | {"ko", on} | {"stage", n}
--        {"endentry", entry} (make the next ending load GKK entry `entry`) | {"lose", on} (P1 HP 0 in every round)
local BOOT = { {"wait", 2400}, {"press", "start"}, {"wait", 580}, {"press", "start"}, {"wait", 300} }  -- title menu
local function menu(k)  -- title menu item k: 0 story, 1 VS, 2 sudden death, 3 training, 4 options, 5 extras
  local s = {}
  for _, x in ipairs(BOOT) do s[#s + 1] = x end
  for _ = 1, k do s[#s + 1] = {"press", "down"} end
  s[#s + 1] = {"press", "circle"}
  return s
end
local function add(s, ...)
  for _, x in ipairs({...}) do s[#s + 1] = x end
  return s
end
local function unlocked()  -- the extras menu, every item unlocked (save block poked to 0xFF at the title menu)
  local s = add({}, BOOT[1], BOOT[2], BOOT[3], BOOT[4], BOOT[5])
  for i = 0, 0x7E do s[#s + 1] = {"poke", 0x800718E8 + i, 0xFF} end
  for _ = 1, 5 do s[#s + 1] = {"press", "down"} end
  return add(s, {"press", "circle"}, {"wait", 400})
end
local function rights(s, n)  -- s + n x (Right, wait): the next comic in the 4-koma viewer
  for _ = 1, n do s[#s + 1] = {"press", "right"}; s[#s + 1] = {"wait", 60} end
  return s
end
local function pick(s, id)  -- move the player-select cursor to character id and confirm (style: Power, or
  -- Speed with --var "PSTYLE='speed'")
  local g = GRID[id]
  add(s, {"ovl", "g04", 0x08}, {"wait", 480})
  if g[1] == 1 then add(s, {"press", "down"}) end
  for _ = 1, g[2] do add(s, {"press", "right"}) end
  add(s, {"press", "circle"}, {"wait", 600})
  if PSTYLE == "speed" then add(s, {"press", "right"}, {"wait", 30}) end
  return add(s, {"press", "circle"}, {"wait", 120}, {"press", "circle"}, {"wait", 120}, {"press", "circle"})
end

local SCENES = {
  title       = add({}, {"wait", 2400}, {"press", "start"}, {"wait", 400}),
  title_menu  = add({}, BOOT[1], BOOT[2], BOOT[3], BOOT[4], BOOT[5], {"wait", 100}),
  opt         = add(menu(4), {"wait", 300}),
  opt_game    = add(menu(4), {"wait", 300}, {"press", "circle"}, {"wait", 200}),
  opt_button  = add(menu(4), {"wait", 300}, {"press", "down"}, {"press", "circle"}, {"wait", 200}),
  opt_sound   = add(menu(4), {"wait", 300}, {"press", "down"}, {"press", "down"}, {"press", "circle"}, {"wait", 200}),
  opt_memcard = add(menu(4), {"wait", 300}, {"press", "down"}, {"press", "down"}, {"press", "down"},
                    {"press", "circle"}, {"wait", 300}),
  extras      = add(menu(5), {"wait", 400}),
  -- extras with everything unlocked: every byte of the save block (RAM 0x800718E8..+0x7E) set to 0xFF at the title
  -- menu (the real unlock byte is not mapped yet) adds アートギャラリー and 4コマ漫画鑑賞. extras_all: that menu;
  -- extras_comics: the 4-koma viewer's page of comic 1 (+ --var "COMIC=n" presses Right n times: comic n+1 of 61);
  -- extras_comics_zoom: its first panel at full size (Circle). Screen byte 0x80071BCD: 10 / 12 / 14.
  extras_all  = unlocked(),
  extras_comics = rights(add(unlocked(), {"press", "down"}, {"press", "down"}, {"press", "down"},
                    {"press", "circle"}, {"wait", 400}), COMIC or 0),
  extras_comics_zoom = add(unlocked(), {"press", "down"}, {"press", "down"}, {"press", "down"}, {"press", "circle"},
                    {"wait", 400}, {"press", "circle"}, {"wait", 400}),
  -- アートギャラリー (also locked on a fresh card): its menu, then its first item
  extras_gallery = add(unlocked(), {"press", "down"}, {"press", "circle"}, {"wait", 400}),
  extras_gallery_view = add(unlocked(), {"press", "down"}, {"press", "circle"}, {"wait", 400}, {"press", "circle"},
                    {"wait", 400}),
  extras_retsuden = add(menu(5), {"wait", 400}, {"press", "circle"}, {"wait", 400}),
  extras_illust   = add(menu(5), {"wait", 400}, {"press", "down"}, {"press", "circle"}, {"wait", 400}),
  story_psel  = add(menu(0), {"ovl", "g04", 0x08}, {"wait", 480}),
  vs_psel     = add(menu(1), {"ovl", "g04", 0x08}, {"wait", 480}),
  sd_psel     = add(menu(2), {"ovl", "g04", 0x08}, {"wait", 480}),
  training_psel = add(menu(3), {"ovl", "g04", 0x08}, {"wait", 480}),
  opt_memcard_save = add(menu(4), {"wait", 300}, {"press", "down"}, {"press", "down"}, {"press", "down"},
                    {"press", "circle"}, {"wait", 300}, {"press", "circle"}, {"wait", 400}),
  opt_memcard_load = add(menu(4), {"wait", 300}, {"press", "down"}, {"press", "down"}, {"press", "down"},
                    {"press", "circle"}, {"wait", 300}, {"press", "down"}, {"press", "circle"}, {"wait", 400}),
  extras_retsuden_page = add(menu(5), {"wait", 400}, {"press", "circle"}, {"wait", 400}, {"press", "circle"},
                    {"wait", 400}, {"press", "circle"}, {"wait", 400}),
  extras_illust_view = add(menu(5), {"wait", 400}, {"press", "down"}, {"press", "circle"}, {"wait", 400},
                    {"press", "circle"}, {"wait", 400}),
  -- Game Settings > 4コマモード ON (5 rows down, right), back to options and the title menu, then story mode: the
  -- loading screens show the fan 4-koma comics (GALOVLCD)
  loading_comic = pick(add(menu(4), {"wait", 300}, {"press", "circle"}, {"wait", 200},
                    {"press", "down"}, {"press", "down"}, {"press", "down"}, {"press", "down"}, {"press", "down"},
                    {"press", "right"}, {"press", "down"}, {"press", "circle"}, {"wait", 200},
                    {"press", "down"}, {"press", "down"}, {"press", "down"}, {"press", "down"}, {"press", "circle"},
                    {"wait", 300}, {"press", "up"}, {"press", "up"}, {"press", "up"}, {"press", "up"},  -- cursor kept
                    {"press", "circle"}), 0),
  -- training: Kaede, the fight starts, then Start opens the training menu
  training     = add(pick(menu(3), 0), {"ovl", "g04", 0x06}, {"wait", 600}),
  training_menu = add(pick(menu(3), 0), {"ovl", "g04", 0x06}, {"wait", 600}, {"press", "start"}, {"wait", 120}),
  -- story fight paused (pause menu, command list entry)
  story_fight  = add(pick(menu(0), 0), {"ovl", "g02", nil}, {"round"}, {"wait", 200}),
  story_pause  = add(pick(menu(0), 0), {"ovl", "g02", nil}, {"round"}, {"wait", 60}, {"press", "start", 10},
                    {"wait", 120}),
  -- losing the first story fight: the continue screen (VCNT, then a TEMP portrait screen); left alone it returns to
  -- player select
  story_continue = add(pick(menu(0), 0), {"ovl", "g02", nil}, {"lose", true}),
}
-- Story mode per selectable character: the first fight, then (KO on, stage counter set to the last regular stage)
-- the win screen, the story cutscenes, the rival and boss fights and the character's ending. The scene flag picks
-- which of those the run stops on; every story scene of one character follows the same path.
for id in pairs(GRID) do
  local s = pick(add(menu(0)), id)
  add(s, {"ovl", "g02", nil}, {"stage", 8}, {"ko", true})
  SCENES[string.format("story_%02d", id)] = s
  -- the same without the stage jump: the first win is followed by the win-quote screen (TEMP, second load)
  SCENES[string.format("storyq_%02d", id)] = add(pick(menu(0), id), {"ovl", "g02", nil}, {"ko", true})
  -- the pause menu's command list (move names) for this character
  SCENES[string.format("cmdlist_%02d", id)] = add(pick(menu(0), id), {"ovl", "g02", nil}, {"round"}, {"wait", 60},
    {"press", "start", 10}, {"wait", 60}, {"press", "down"}, {"press", "circle"}, {"wait", 200})
end
-- Endings by GKK entry (E00..E1B = 0x49..0x5B), played after Kaede's boss fight with the ending table patched.
for e = 0x49, 0x5B do
  local s = pick(add(menu(0)), 0)
  add(s, {"ovl", "g02", nil}, {"stage", 8}, {"ko", true}, {"endentry", e})
  SCENES[string.format("ending_%02X", e)] = s
end

-- <scene>_v<N>: the scene with the string viewer on string N (VIEW=N), e.g. story_00_kgm_v7
local NAME = SCENE or ""
do
  local b, v = NAME:match("^(.-)_v(%d+)$")
  if b then NAME = b; VIEW = VIEW or tonumber(v) end
end
if NAME ~= "" and not SCENES[NAME] then
  -- story_<id>_<part> scenes share story_<id>'s path; their flag (scenes.tsv) says where to stop
  local base = NAME:match("^(story_%d%d)_")
  if base and NAME:match("_winquote$") then base = base:gsub("story_", "storyq_") end
  if base and SCENES[base] then SCENES[NAME] = SCENES[base] else error("warp.lua: no scene " .. tostring(SCENE)) end
end

-- Where a scene stops: the nth time its flag turns true (a story path loads TEMP twice), then `settle` frames on,
-- where the scene's text is up. Keyed by the scene's last word (story_00_kgm -> kgm); default {nth 1, 60}.
local PART = {
  vs       = { nth = 1, settle = 400 },  -- TEMP before the first fight: the VS portraits and name banners
  winquote = { nth = 2, settle = 300 },  -- TEMP after the first win (no stage jump): the win quote
  win      = { nth = 1, settle = 100 },  -- MSD after the first win (two lines on black)
  kgm      = { nth = 1, settle = 1200 }, -- Kagami cutscene after the first win (subtitles)
  rival    = { nth = 2, settle = 450 },  -- TEMP again, before the rival fight (330 ended before Kagami's plate)
  ending   = { nth = 1, settle = 520 },  -- the ending's opening (subtitles; E0F/E10 run under 900 frames)
  continue = { nth = 2, settle = 300 },  -- TEMP after the continue screen (VCNT) of a lost fight
  results  = { nth = 3, settle = 300 },  -- TEMP a third time, after the credits: portrait and score
  theend   = { nth = 3, settle = 2000 }, -- the same TEMP load, ~2000 frames on: "The End"
  comic    = { nth = 1, settle = 120 },  -- the "TIMS" loader is resident only ~45 frames; the comic stays longer
                                         -- (25 stopped ~7 frames before the comic on the subtitle build)
}
local part = PART[NAME:match("_(%a+)$") or ""] or NAME:match("^ending_") and PART.ending or {}
local nth, settle = part.nth or 1, SETTLE or part.settle or 60

local steps = NAME ~= "" and SCENES[NAME] or {}
local pc, waitN, ko, okAt, last, hits, lose = 1, 0, KO, nil, nil, 0, false

local function step(n)
  while true do
    if waitN > 0 then waitN = waitN - 1; return end
    local s = steps[pc]
    if not s then return end
    local op = s[1]
    if op == "wait" then waitN = s[2]; pc = pc + 1
    elseif op == "press" then  -- hold, then 20 idle frames before the next step
      L.press(s[2], s[3] or 6); L.press("-", 20)
      waitN = (s[3] or 6) + 20; pc = pc + 1
    elseif op == "poke" then poke(s[2], s[3]); pc = pc + 1
    elseif op == "ovl" then
      local id = peek(BASE[s[2]])
      if s[3] == nil then  -- any story battle overlay (B00..B0E = ids 0x1A..0x28) resident and a fight running
        if not (id >= 0x1A and id <= 0x28 and fighter_hp(1) and fighter_hp(2)) then return end
      elseif id ~= s[3] then return end
      L.log(string.format("STEP ovl %s %02X frame %d", s[2], id, n)); pc = pc + 1
    elseif op == "round" then  -- a round is running (clock started)
      local t = peek(TIMER)
      if not (fighter_hp(1) and t > 0 and t < 0x59) then return end
      pc = pc + 1
    elseif op == "ko" then ko = s[2]; pc = pc + 1
    elseif op == "stage" then poke16(STAGE, s[2]); pc = pc + 1
    elseif op == "endentry" then
      for i = 0, 17 do poke(END_TABLE + i, s[2]) end
      pc = pc + 1
    elseif op == "lose" then lose = s[2]; pc = pc + 1
    else error("warp.lua: bad step " .. tostring(op)) end
  end
end

L.on_frame(function(n)
  step(n)
  if VIEW then view_strings() end
  if GOD then local a = fighter_hp(1); if a then poke16(a, 0x100) end end
  if ko then  -- only once the round clock runs (a KO during a boss intro hung the game for ids 5 and 7)
    local a, t = fighter_hp(2), peek(TIMER)
    if a and t > 0 and t < 0x59 then poke16(a, 0) end
  end
  if lose then  -- P1 loses every round
    local a, t = fighter_hp(1), peek(TIMER)
    if a and t > 0 and t < 0x59 then poke16(a, 0) end
  end
  if SCENE_FLAG then
    -- menu scenes count only once their path is played; story parts count every load (the prologue comes first)
    local ok = ((steps[pc] == nil and waitN == 0) or part.nth ~= nil) and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
      if ok then
        hits = hits + 1
        if hits == nth then okAt = n end
      end
    end
    if okAt and not NOSTOP and n >= okAt + settle and ok then L.stop() end
  end
end)
