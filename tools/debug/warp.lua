-- Debug warp for MasMon Kids (PS1, SLPS-01426).
-- Cold-boots from the disc, skips TO.STR/MOV.STR once SLPS_014.26 finishes loading into RAM,
-- patches main() in RAM (+ PCSX.invalidateCache()) to enter the target screen cleanly through
-- the game's own routines (no --debugger required!), and optionally queues menu inputs.
--
-- Usage:
--   python -X utf8 tools/skill.py emu.py ROM --out work/qa/warp --script tools/debug/warp.lua \
--       --var "SCENE='prep_main'" --frames 1400 --sheet
--   Optional vars: GOD=1, FAST=1, STAGE=N, EVENT=N, SCENE_FLAG=0x80..., SCENE_VAL=0x..

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
local function r16(a) local o = a % 0x200000; return mem[o] + mem[o+1]*256 end
local function w16(a, v) local o = a % 0x200000; mem[o] = v % 256; mem[o+1] = math.floor(v / 256) % 256 end
local function r32(a)
  local o = a % 0x200000
  return mem[o] + mem[o+1]*256 + mem[o+2]*65536 + mem[o+3]*16777216
end
local function w32(a, v)
  local o = a % 0x200000
  mem[o]   = v % 256
  mem[o+1] = math.floor(v / 256) % 256
  mem[o+2] = math.floor(v / 65536) % 256
  mem[o+3] = math.floor(v / 16777216) % 256
end
local function j_insn(target) return 0x08000000 + math.floor((target % 0x10000000) / 4) end
local function jal_insn(target) return 0x0C000000 + math.floor((target % 0x10000000) / 4) end
local function addiu(rt, rs, imm) return 0x24000000 + rs*0x200000 + rt*0x10000 + (imm % 0x10000) end
local function ori(rt, rs, imm) return 0x34000000 + rs*0x200000 + rt*0x10000 + (imm % 0x10000) end
local function lui(rt, imm) return 0x3C000000 + rt*0x10000 + (imm % 0x10000) end
local function sb(rt, base, imm) return 0xA0000000 + base*0x200000 + rt*0x10000 + (imm % 0x10000) end
local function sh(rt, base, imm) return 0xA4000000 + base*0x200000 + rt*0x10000 + (imm % 0x10000) end
local function sw(rt, base, imm) return 0xAC000000 + base*0x200000 + rt*0x10000 + (imm % 0x10000) end

-- PROJECT 1: sentinel proving the entire 1 MB SLPS_014.26 has finished loading into RAM
-- (0x801E0158 = "bu00" near the very end of SLPS_014.26, and 0x800E6E10 = jal 0x80159844)
local function exe_loaded()
  return r32(0x800E6E10) == 0x0C056611 and r32(0x801E0158) == 0x30307562
end

-- PROJECT 2: scene table.
-- Kinds:
--   "title"      : title screen (optional route after title settles)
--   "load"       : Continue / Load screen (0x80159180)
--   "narration"  : narration screen 0x80169714(narr)
--   "event"      : event dialogue 0x80169BCC with stage/event (skips narration unless keep_narr=true)
--   "select"     : master/monster select (0x801556C8(0) or (1))
--   "prep"       : prep / spellbook / shop screen (PRE.BIN[0] 0x80022C68)
--   "card"       : mission title card (MISTAI.BIN 0x80177DAC)
--   "battle"     : tactical battle (0x800E8F68), optional post-enter RAM writes or inputs
--   "results"    : stage clear / bonus results (0x8015476C)
--   "save"       : inter-stage save screen (0x801589A8)
--   "ending"     : ending & credits (0x80179E40)
local SCENES = {
  title              = { kind = "title", inputs = { {200,"-"}, {6,"circle"}, {40,"-"} } },
  title_sound        = { kind = "title", inputs = { {200,"-"}, {6,"circle"}, {50,"-"}, {6,"down"}, {20,"-"}, {6,"down"}, {20,"-"}, {6,"circle"}, {40,"-"} } },
  title_load         = { kind = "load" },

  narration_prologue = { kind = "narration", stage = 0,  narr = 5 },
  narration_ch1      = { kind = "narration", stage = 1,  narr = 1 },
  narration_ch2      = { kind = "narration", stage = 2,  narr = 2 },
  narration_ch12     = { kind = "narration", stage = 12, narr = 3 },
  narration_badend   = { kind = "narration", stage = 0,  narr = 4 },

  event_s00_pre      = { kind = "event", stage = 0,  event = 0 },
  event_s00_post     = { kind = "event", stage = 0,  event = 1 },
  event_s12_pre      = { kind = "event", stage = 12, event = 24 },
  event_tv_news      = { kind = "event", stage = 24, event = 0x2A },
  event_s33_post     = { kind = "event", stage = 33, event = 67 },

  select_master      = { kind = "select", stage = 10, which = 0 },
  select_monster     = { kind = "select", stage = 10, which = 1 },

  prep_main          = { kind = "prep", stage = 10, gold = 50000, give_books = true },
  prep_spellbook     = { kind = "prep", stage = 10, gold = 50000, give_books = true,
                         inputs = { {380,"-"}, {8,"circle"}, {90,"-"}, {8,"circle"}, {90,"-"} } },
  prep_shop          = { kind = "prep", stage = 10, gold = 50000, give_books = true,
                         inputs = { {380,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {140,"-"} } },
  prep_shop_buy_orb  = { kind = "prep", stage = 10, gold = 50000, give_books = true,
                         inputs = { {380,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {260,"-"}, {8,"circle"}, {130,"-"}, {8,"circle"}, {120,"-"} } },
  prep_shop_buy_book = { kind = "prep", stage = 10, gold = 50000, give_books = true,
                         inputs = { {380,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {260,"-"}, {8,"circle"}, {130,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {120,"-"} } },
  prep_shop_sell     = { kind = "prep", stage = 10, gold = 50000, give_books = true,
                         inputs = { {380,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {260,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {130,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {120,"-"} } },

  -- Stress-test prep scenes (max numbers/widest books, zero gold/books, late stage widest master)
  stress_max_books   = { kind = "prep", stage = 10, gold = 999999, stress = "max",
                         inputs = { {380,"-"}, {8,"circle"}, {90,"-"}, {8,"circle"}, {90,"-"}, {8,"circle"}, {90,"-"} } },
  stress_max_shop    = { kind = "prep", stage = 10, gold = 999999, stress = "max",
                         inputs = { {380,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {260,"-"}, {8,"circle"}, {130,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {120,"-"} } },
  stress_zero_books  = { kind = "prep", stage = 5, gold = 0, stress = "zero",
                         inputs = { {380,"-"}, {8,"circle"}, {90,"-"}, {8,"down"}, {30,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {90,"-"} } },
  stress_zero_shop   = { kind = "prep", stage = 5, gold = 0, stress = "zero",
                         inputs = { {380,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {260,"-"}, {8,"circle"}, {130,"-"}, {8,"circle"}, {120,"-"}, {8,"circle"}, {120,"-"} } },
  stress_late_prep   = { kind = "prep", stage = 33, master = 44, gold = 999999, stress = "late",
                         inputs = { {380,"-"}, {8,"circle"}, {90,"-"}, {8,"circle"}, {90,"-"} } },

  mission_card_00    = { kind = "card", stage = 0 },
  mission_card_20    = { kind = "card", stage = 20 },
  mission_card_31    = { kind = "card", stage = 33 },

  battle_s00         = { kind = "battle", stage = 0 },
  battle_s12         = { kind = "battle", stage = 12 },
  battle_unit_menu   = { kind = "battle", stage = 0 },
  battle_info_menu   = { kind = "battle", stage = 0,
                         inputs = { {1580,"-"}, {8,"right"}, {30,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {90,"-"} } },
  battle_unit_info   = { kind = "battle", stage = 0,
                         inputs = { {1580,"-"}, {8,"right"}, {30,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {90,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {90,"-"} } },
  battle_system_menu = { kind = "battle", stage = 0,
                         inputs = { {1580,"-"}, {8,"right"}, {30,"-"}, {8,"down"}, {30,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {90,"-"} } },
  battle_config      = { kind = "battle", stage = 0,
                         inputs = { {1580,"-"}, {8,"right"}, {30,"-"}, {8,"down"}, {30,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {90,"-"}, {8,"down"}, {30,"-"}, {8,"down"}, {30,"-"}, {8,"circle"}, {90,"-"} } },
  battle_gameover    = { kind = "battle", stage = 0, gameover = true },

  stage_results      = { kind = "battle", stage = 0, win_results = true },
  interstage_save    = { kind = "save", stage = 0 },
  ending_credits     = { kind = "ending", stage = 33 },
  ending_illust      = { kind = "ending", stage = 33 },
}

-- Dynamic override support: --var "SCENE='custom'" --var STAGE=5 --var EVENT=10
local function get_scene(name)
  if SCENES[name] then return SCENES[name] end
  local n = name:match("^event_(%d+)$")
  if n then local ev = tonumber(n); return { kind = "event", stage = math.floor(ev/2), event = ev } end
  n = name:match("^card_(%d+)$")
  if n then local c = tonumber(n); return { kind = "card", stage = math.min(c, 33), card = c } end
  n = name:match("^battle_(%d+)$")
  if n then return { kind = "battle", stage = tonumber(n) } end
  n = name:match("^prep_(%d+)$")
  if n then return { kind = "prep", stage = tonumber(n), gold = 50000 } end
  n = name:match("^select_monster_(%d+)$")
  if n then return { kind = "select", stage = tonumber(n), which = 1 } end
  return nil
end

-- PROJECT 3: patch SLPS_014.26 main() in RAM before 0x800E6DC8 executes.
-- Uses dead movie-call space 0x800E6DD0..0x800E6E08 (15 insns) for a tiny setup stub when needed.
local function apply_patch(sc)
  local stage = STAGE or sc.stage or 0
  local event = EVENT or sc.event or (stage * 2)
  local gold  = sc.gold or 0

  -- Always skip TO.STR & MOV.STR: jump over 0x800E6DC8..0x800E6E08 to 0x800E6E0C
  w32(0x800E6DC8, j_insn(0x800E6E0C))
  w32(0x800E6DCC, 0) -- nop

  if sc.kind == "title" then
    PCSX.invalidateCache()
    return
  end

  if sc.kind == "load" then
    -- Skip Title, jump straight to Continue/Load (0x800E6E48 -> jal 0x80159180)
    w32(0x800E6E10, j_insn(0x800E6E48))
    w32(0x800E6E14, 0)
    PCSX.invalidateCache()
    return
  end

  -- All remaining scenes enter New Game init (0x800E6E98 -> 0x800EF834), which ends at:
  --   0x800E6EE8: lui $at, 0x801e
  --   0x800E6EEC: sb  $zero, 0x598($at)
  --   0x800E6EF0: lui $v0, 0x801e
  -- Redirect 0x800E6E10 -> 0x800E6E98.
  w32(0x800E6E10, j_insn(0x800E6E98))
  w32(0x800E6E14, 0)

  -- Replace 0x800E6EE8..0x800E6EEC with a jump to our setup stub at 0x800E6DD0 (dead movie code!)
  -- Stub sets stage (0x801E0598), optional gold (0x801E05BC), optional event (0x801E08AC), then jumps back!
  local pc = 0x800E6DD0
  local function emit(insn) w32(pc, insn); pc = pc + 4 end
  emit(lui(1, 0x801E))                  -- lui $at, 0x801E
  emit(ori(2, 0, stage))                -- ori $v0, $zero, stage
  emit(sb(2, 1, 0x0598))                -- sb  $v0, 0x0598($at)
  if gold > 0 then
    emit(lui(2, math.floor(gold / 65536)))
    emit(ori(2, 2, gold % 65536))
    emit(sw(2, 1, 0x05BC))              -- sw  $v0, 0x05BC($at)
  end
  if sc.kind == "prep" then
    emit(ori(2, 0, MASTER or sc.master or 52)) -- 52 = Kairi (PRE 0x1020 table)
    emit(sb(2, 1, 0x053C))              -- sb  $v0, 0x053C($at)
  end
  if sc.kind == "narration" then
    -- Call 0x80169714(narr) directly, then loop forever at 0x800E6E10
    emit(ori(4, 0, sc.narr))            -- ori $a0, $zero, narr
    emit(jal_insn(0x80169714))          -- jal 0x80169714
    emit(0)                             -- nop
    emit(j_insn(0x800E6E10))
    emit(0)
  elseif sc.kind == "ending" then
    -- Call 0x80179E40 directly!
    emit(jal_insn(0x80179E40))
    emit(0)
    emit(j_insn(0x800E6E10))
    emit(0)
  elseif sc.kind == "save" then
    -- Call 0x801589A8 (inter-stage save screen) directly!
    emit(jal_insn(0x801589A8))
    emit(0)
    emit(j_insn(0x800E6E10))
    emit(0)
  else
    -- Return to 0x800E6EF0 (normal stage progression!)
    emit(j_insn(0x800E6EF0))
    emit(0)
  end
  w32(0x800E6EE8, j_insn(0x800E6DD0))
  w32(0x800E6EEC, 0)

  if sc.kind == "event" then
    -- Override event ID right before jal 0x80169BCC:
    -- 0x800E6EFC: sll $v0, $v0, 1  -> ori $v0, $zero, event
    w32(0x800E6EFC, ori(2, 0, event))
    -- Skip pre-event narration (0x80169D54: jal 0x80169714) unless keep_narr
    if not sc.keep_narr then
      w32(0x80169D54, 0)
    end
  elseif sc.kind == "select" then
    -- Skip pre-battle event (0x800E6F08: jal 0x80169BCC) -> nop; let 0x800F0394(0..stage) unlock roster!
    w32(0x800E6F08, 0)
    if sc.which == 1 then
      -- Skip Master select (0x800E6F4C: jal 0x801556C8(0)) -> nop
      w32(0x800E6F4C, 0)
    end
  elseif sc.kind == "prep" then
    w32(0x800E6F08, 0)                  -- skip event
    w32(0x800E6F4C, j_insn(0x800E6FB0)) -- skip select -> 0x800E6FB0 (0x800F0848 stage setup -> Prep)
    w32(0x800E6F50, 0)
  elseif sc.kind == "card" then
    w32(0x800E6F08, 0)                  -- skip event
    w32(0x800E6F4C, j_insn(0x800E6FB0)) -- skip select
    w32(0x800E6F50, 0)
    w32(0x800E7164, j_insn(0x800E7174)) -- skip prep -> Mission Card!
    w32(0x800E7168, 0)
    if sc.card ~= nil then
      -- Force MISTAI.BIN card index (0..35) directly into 0xb90($sp) inside 0x80177DAC
      w32(0x80177FA4, ori(3, 0, sc.card)) -- ori $v1, $zero, sc.card
      w32(0x80177FA8, sb(3, 29, 0x0B90))  -- sb  $v1, 0xb90($sp)
      w32(0x80177FAC, 0)
      w32(0x80177FB0, 0)
    end
  elseif sc.kind == "battle" or sc.kind == "results" then
    w32(0x800E6F08, 0)                  -- skip event
    w32(0x800E6F4C, j_insn(0x800E6FB0)) -- skip select
    w32(0x800E6F50, 0)
    w32(0x800E7164, j_insn(0x800E7184)) -- skip prep & card -> Battle load!
    w32(0x800E7168, 0)
    if sc.kind == "results" then
      -- Skip battle loop (0x800E73A8: jal 0x800E8F68) -> nop! (leaves 0x801E0500=0 -> Stage Results!)
      w32(0x800E73A8, 0)
    end
  end

  PCSX.invalidateCache()
end

-- PROJECT 4: opt-in cheats
local function cheats()
  if GOD then
    -- Keep gold topped up; battle unit HP pin added once unit struct is confirmed
    if r32(0x801E05BC) < 99999 then w32(0x801E05BC, 99999) end
  end
  if FAST then
    -- Speed up dialogue typewriter delay without breaking done_flag
    local p = r32(0x801E0864)
    if p >= 0x80020000 and p < 0x801F0000 and peek(p + 0x10C) == 4 and peek(p + 0x10D) == 1 and peek(p + 0x110) == 0 then
      poke(p + 0x10E, 1)
      poke(p + 0x10F, 1)
    end
  end
end

local has_scene = SCENE ~= nil and SCENE ~= ""
local sc = has_scene and get_scene(SCENE) or nil
if has_scene and not sc then error("warp.lua: no scene " .. tostring(SCENE)) end

local warped = not has_scene
local queued_inputs = false
local gave_books = false
local triggered_go = false
local triggered_win = false
local last = nil

L.on_frame(function(n)
  if warped then cheats() end

  if not warped and exe_loaded() then
    apply_patch(sc)
    warped = true
    L.log("WARP " .. SCENE .. " frame " .. n)
  end

  -- Populate spellbooks / orbs once stage setup has run (around frame 950)
  if warped and sc and (sc.give_books or sc.stress) and not gave_books and n >= 950 then
    gave_books = true
    if sc.stress == "max" then
      for i = 0, 5 do w16(0x801EAEB8 + i * 2, 99) end
      local top = {10, 11, 12, 100, 132, 139, 168, 194, 202}
      for i = 0, 63 do
        local bid = top[i + 1] or i
        poke(0x801CBDA0 + i * 2, bid)
        poke(0x801CBDA0 + i * 2 + 1, 9)
      end
    elseif sc.stress == "zero" then
      for i = 0, 5 do w16(0x801EAEB8 + i * 2, 0) end
      for i = 0, 63 do
        poke(0x801CBDA0 + i * 2, 0xFF)
        poke(0x801CBDA0 + i * 2 + 1, 0)
      end
    elseif sc.stress == "late" then
      for i = 0, 5 do w16(0x801EAEB8 + i * 2, 1) end
      local top = {10, 194, 202, 100, 132, 139, 168, 0}
      for i = 0, 63 do
        if top[i + 1] then
          poke(0x801CBDA0 + i * 2, top[i + 1])
          poke(0x801CBDA0 + i * 2 + 1, 1)
        else
          poke(0x801CBDA0 + i * 2, 0xFF)
          poke(0x801CBDA0 + i * 2 + 1, 0)
        end
      end
    else
      for i = 0, 7 do
        poke(0x801CBDA0 + i * 2, i)
        poke(0x801CBDA0 + i * 2 + 1, 5)
      end
    end
  end

  -- Queue scripted menu inputs once the screen has booted (after frame 870)
  if warped and sc and sc.inputs and not queued_inputs and n >= 880 then
    queued_inputs = true
    for _, step in ipairs(sc.inputs) do L.press(step[2], step[1]) end
  end

  -- Battle Game Over trigger: once battle is active (0x801E04EA == 1 and fade finished 0x801E05EA == 0)
  if warped and sc and sc.gameover and not triggered_go and n >= 1200 then
    if peek(0x801E04EA) == 1 and peek(0x801E05EA) == 0 then
      triggered_go = true
      poke(0x801E0705, 10) -- mode 10 = Game Over (0x8010A810)
      poke(0x801E0704, 0)
      L.log("TRIGGER_GAMEOVER frame " .. n)
    end
  end

  -- Battle Victory -> Stage Results trigger: once battle VRAM is live, exit cleanly with Victory!
  if warped and sc and sc.win_results and not triggered_win and n >= 1450 then
    if peek(0x801E04EA) == 1 and peek(0x801E05EA) == 0 then
      triggered_win = true
      w16(0x801E063C, 5)   -- enemies defeated -> stage bonus
      w32(0x801E0500, 0)   -- victory
      poke(0x801E051C, 0)  -- not bad end
      poke(0x801E05DE, 1)  -- exit battle loop cleanly -> 0x8015476C Stage Results!
      L.log("TRIGGER_RESULTS frame " .. n)
    end
  end

  if DUMP_STATE and FRAMES and n == FRAMES - 1 then
    L.log(string.format(
      "STATE stg=%02X ev=%02X bgm=%02X bat=%02X bmode=%02X bsub=%02X ov0=%02X sv=%02X dlg=%08X",
      peek(0x801E0598), peek(0x801E08AC), peek(0x801E04E8), peek(0x801E04EA),
      peek(0x801E0705), peek(0x801E0704), peek(0x80020000), peek(0x801E0625),
      r32(0x801E0864)
    ))
  end

  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
