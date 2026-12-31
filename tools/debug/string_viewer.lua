-- In-game String Viewer for MasMon Kids (PS1, SLPS-01426).
-- Cold-boots directly into Stage 0 pre-battle event (skipping intro movies, title, and prologue),
-- waits for the real dialogue window to open, then feeds every string from VIEW_LIST (a file of
-- "id<TAB>hex_bytes" lines) into the game's own dialogue renderer (0x80168DC0 -> 0x80149734),
-- stepping through every page break (0x15), shooting every page, and logging "TEXT <id>" for
-- textcover.py. Works without --debugger at full headless speed.
--
-- Usage:
--   python -X utf8 tools/skill.py emu.py ROM --out work/qa/viewer --script tools/debug/string_viewer.lua \
--       --var "VIEW_LIST='work/qa/viewer/list.tsv'" --frames 3000

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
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

local function exe_loaded()
  return r32(0x800E6E10) == 0x0C056611 and r32(0x801E0158) == 0x30307562
end

-- Parse VIEW_LIST: lines of "id<TAB>hexbytes[<TAB>cover_hex]" (or "id<TAB>@80xxxxxx[<TAB>cover_hex]")
local items = {}
if not VIEW_LIST or VIEW_LIST == "" then error("string_viewer.lua: set --var VIEW_LIST='path'") end
local fh = assert(io.open(VIEW_LIST, "r"), "cannot open VIEW_LIST: " .. tostring(VIEW_LIST))
for line in fh:lines() do
  line = line:gsub("\r$", "")
  if line ~= "" and line:sub(1, 1) ~= "#" then
    local id, spec, cover = line:match("^([^\t]+)\t([^\t]+)\t([^\t]+)$")
    if not id then
      id, spec = line:match("^([^\t]+)\t(.+)$")
    end
    if id and spec then
      items[#items + 1] = { id = id, spec = spec, cover = cover }
    end
  end
end
fh:close()
if #items == 0 then error("string_viewer.lua: VIEW_LIST is empty") end

-- Write raw bytes (sanitizing 0x16 portrait indices > 3 to 0xFF and stripping 0x1B actor anims)
-- into staging buffer 0x80013400 (unused tail of COMD[0] 8 KB arena 0x80012000..0x80013FFF).
local STAGE_BUF = 0x80013400
local function load_string(spec)
  local raw = {}
  if spec:sub(1, 1) == "@" then
    local addr = tonumber(spec:sub(2), 16)
    local p = addr
    while p < addr + 2048 do
      local b = peek(p); p = p + 1
      if b == 0x02 or b == 0x1F or b == 0x00 then break end
      raw[#raw + 1] = b
      -- Argument bytes (including portrait 02) are not terminators.
      local argc = b == 0x1B and 2 or (b == 0x16 or b == 0x1A) and 1 or 0
      for _ = 1, argc do
        raw[#raw + 1] = peek(p); p = p + 1
      end
    end
  else
    for hex in spec:gmatch("%x%x") do
      raw[#raw + 1] = tonumber(hex, 16)
    end
  end

  local out = {}
  local i = 1
  -- Keep optional leading 0x1D (plain box vs speech bubble)
  if raw[1] == 0x1D then
    out[#out + 1] = 0x1D
    i = 2
  end
  -- Ensure leading 0x16 0xFF (no portrait) unless a safe portrait (0..3 or 0xFF) is already first
  if raw[i] == 0x16 and raw[i + 1] then
    local p = raw[i + 1]
    out[#out + 1] = 0x16
    out[#out + 1] = (p <= 3 or p == 0xFF) and p or 0xFF
    i = i + 2
  else
    out[#out + 1] = 0x16
    out[#out + 1] = 0xFF
  end

  while i <= #raw do
    local b = raw[i]
    if b == 0x02 then
      break
    elseif b == 0x16 then
      local p = raw[i + 1] or 0xFF
      out[#out + 1] = 0x16
      out[#out + 1] = (p <= 3 or p == 0xFF) and p or 0xFF
      i = i + 2
    elseif b == 0x1B then
      -- Skip 3-byte actor emotion command (1B actor anim) so unloaded actors aren't touched
      i = i + 3
    elseif b == 0x1A then
      out[#out + 1] = 0x1A
      out[#out + 1] = raw[i + 1] or 0
      i = i + 2
    elseif b == 0x1C then
      -- Skip timed pause in viewer mode
      i = i + 1
    elseif b == 0x1F then
      break
    else
      out[#out + 1] = b
      i = i + 1
    end
  end
  out[#out + 1] = 0x02

  for k = 1, #out do
    poke(STAGE_BUF + k - 1, out[k])
  end
  poke(STAGE_BUF + #out, 0)
  return STAGE_BUF
end

local patched = false
local state = "wait_dlg"  -- wait_dlg -> load -> wait_render -> settle -> done
local idx = 1
local page = 0
local wait_frames = 0
local pending_more = false
local dlg_ptr = 0

L.on_frame(function(n)
  if not patched and exe_loaded() then
    patched = true
    -- Skip movies, Title, and Stage 0 prologue narration -> straight to event_s00_pre!
    w32(0x800E6DC8, j_insn(0x800E6E0C))
    w32(0x800E6DCC, 0)
    w32(0x800E6E10, j_insn(0x800E6E98))
    w32(0x800E6E14, 0)
    w32(0x80169D54, 0) -- skip narration 5
    PCSX.invalidateCache()
    L.log("VIEWER_PATCH frame " .. n)
    return
  end
  if not patched then return end

  if state == "wait_dlg" then
    local p = r32(0x801E0864)
    if p >= 0x80020000 and p < 0x801F0000 then
      local st = peek(p + 0x10C)
      if st >= 4 and st <= 5 then
        dlg_ptr = p
        state = "load"
        L.log(string.format("VIEWER_READY dlg=%08X frame=%d count=%d", dlg_ptr, n, #items))
      end
    end
    return
  end

  if wait_frames > 0 then
    wait_frames = wait_frames - 1
    return
  end

  if state == "load" then
    if idx > #items then
      L.log("VIEWER_DONE " .. (#items) .. " strings at frame " .. n)
      state = "done"
      L.stop()
      return
    end
    local it = items[idx]
    local addr = load_string(it.spec)
    page = 1
    w32(dlg_ptr + 0x100, addr)
    poke(dlg_ptr + 0x10C, 1) -- reopen/clear box & parse 0x1D/0x16
    poke(dlg_ptr + 0x10D, 0)
    poke(dlg_ptr + 0x110, 0)
    poke(dlg_ptr + 0x114, 0)
    poke(dlg_ptr + 0x116, 0) -- disable camera pan to actor so dlg goes straight to state 3->4!
    if it.cover then
      L.log("TEXT " .. it.cover .. " " .. it.id)
    else
      L.log("TEXT " .. it.id)
    end
    state = "wait_render"
    wait_frames = 10
    return
  end

  if state == "wait_render" then
    local st = peek(dlg_ptr + 0x10C)
    local sub = peek(dlg_ptr + 0x10D)
    local done_flag = peek(dlg_ptr + 0x110)
    -- Speed up typing while actively drawing (sub == 1) by setting char delay to 1
    if st == 4 and sub == 1 and done_flag == 0 then
      poke(dlg_ptr + 0x10E, 1)
      poke(dlg_ptr + 0x10F, 1)
      return
    end
    if done_flag == 1 or sub == 2 or st == 5 then
      pending_more = (sub == 2 and done_flag == 0)
      state = "settle"
      wait_frames = 4 -- let GPU double-buffer swap so front buffer has full rendered page
      return
    elseif sub == 4 then
      -- Timed pause: tap Circle
      L.press("circle", 3)
      wait_frames = 6
    end
    return
  end

  if state == "settle" then
    local it = items[idx]
    local d = 0x801E09D8
    L.log(string.format("BOX %s %dx%d pitch=%d", it.id, peek(d+4)*4, peek(d+6), peek(d+11)))
    local shot_name = string.format("%04d_%s_p%d.png", idx, it.id:gsub("[^%w_%-]", "_"), page)
    L.shot(shot_name)
    L.log(string.format("SHOT %s id=%s page=%d frame=%d more=%s", shot_name, it.id, page, n, tostring(pending_more)))
    if pending_more then
      page = page + 1
      poke(dlg_ptr + 0x114, 0)
      L.press("circle", 4)
      state = "wait_render"
      wait_frames = 10
    else
      idx = idx + 1
      state = "load"
      wait_frames = 2
    end
  end
end)
