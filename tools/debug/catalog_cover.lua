-- Render every live EXE & PRE catalog string through the game's real MIPS renderers
-- (0x80149734 shared renderer or 0x8014A780 4px compact renderer) and log "TEXT <hex> <id>"
-- for textcover.py. Requires --debugger.
--
-- Usage:
--   Shared mode (boot narration_ch1):
--     --var "MODE='shared'" --var "CAT_LIST='path/to/shared.tsv'"
--     Each TSV row: id<TAB>hex_bytes<TAB>cover_hex
--   Compact mode (boot battle_s00):
--     --var "MODE='compact'" --var "CAT_LIST='path/to/compact.tsv'"
--     Each TSV row: id<TAB>ram_addr_hex<TAB>cover_hex

local mem = PCSX.getMemPtr()
local function r16(i) return mem[i] + mem[i+1]*256 end
local function w16(i, v) mem[i] = v % 256; mem[i+1] = math.floor(v / 256) % 256 end
local function r32(i) return (r16(i) + r16(i+2)*65536) % 0x200000 end
local function w32(i, v) w16(i, v); w16(i+2, math.floor(v / 65536)) end

local items = {}
if not CAT_LIST or CAT_LIST == "" then error("catalog_cover.lua: set CAT_LIST") end
local fh = assert(io.open(CAT_LIST, "r"), "cannot open " .. tostring(CAT_LIST))
for line in fh:lines() do
  line = line:gsub("\r$", "")
  if line ~= "" and line:sub(1, 1) ~= "#" then
    local id, spec, cover = line:match("^([^\t]+)\t([^\t]+)\t([^\t]+)$")
    if id and spec and cover then
      items[#items + 1] = { id = id, spec = spec, cover = cover }
    end
  end
end
fh:close()
if #items == 0 then error("catalog_cover.lua: CAT_LIST is empty") end

local index = 1
local done = false

if MODE == "compact" then
  -- On narration_ch1, patch 0x8014A3B4 (jal 0x80149734) -> jal 0x8014A780 (4px compact renderer)
  -- and feed each unit_name / terrain RAM address directly into $a0 (1 string per frame!).
  local active = false
  local patched_jal = false
  local last = {}
  local d = 0x1E09D8
  L.on_exec(0x8014A3A4, function()
    if done then return end
    if not patched_jal then
      patched_jal = true
      w32(0x14A3B4, 0x0C0529E0) -- jal 0x8014A780
      PCSX.invalidateCache()
    end
    local it = items[index]
    if not it then
      done = true
      L.log("CATALOG_DONE compact " .. #items)
      return
    end
    local dlg = r32(0x1E0864)
    local dst = r32(0x1E0530)
    for i = 0, 15 do last[i] = mem[d + i] end
    w32(dlg + 0x100, tonumber(it.spec, 16))
    mem[dlg + 0x117] = 1
    mem[dlg + 0x10E] = 1
    for i = 0, 1535 do mem[dst + i] = 0 end
    w16(d + 4, 72 / 4)
    w16(d + 6, 12)
    mem[d + 14] = 0
    mem[d + 15] = 0
    active = true
  end)
  L.on_exec(0x8014A3BC, function()
    if not active then return end
    active = false
    for i = 0, 15 do mem[d + i] = last[i] end
    local it = items[index]
    L.log("TEXT " .. it.cover .. " " .. it.id)
    index = index + 1
    if index > #items then
      done = true
      L.log("CATALOG_DONE compact " .. #items)
    end
  end)
  L.on_frame(function()
    if done then L.stop() end
  end)
else
  -- Shared mode on narration_ch1: feed up to 1 string per hit of 0x8014A3A4
  local active = false
  local last = {}
  local d = 0x1E09D8
  L.on_exec(0x8014A3A4, function()
    if done then return end
    local it = items[index]
    if not it then
      done = true
      L.log("CATALOG_DONE shared " .. #items)
      return
    end
    local dlg = r32(0x1E0864)
    local dst = r32(0x1E0530)
    for i = 0, 15 do last[i] = mem[d + i] end
    local off = 0x12000
    local lastb = 0
    for b in it.spec:gmatch("%x%x") do
      local v = tonumber(b, 16)
      mem[off] = v
      lastb = v
      off = off + 1
    end
    if lastb ~= 0x02 and lastb ~= 0x1F then
      mem[off] = 0x02
      off = off + 1
    end
    mem[off] = 0
    w32(dlg + 0x100, 0x80012000)
    mem[dlg + 0x117] = 1
    mem[dlg + 0x10E] = 1
    for i = 0, 1535 do mem[dst + i] = 0 end
    w16(d + 4, 240 / 4)
    w16(d + 6, 48)
    mem[d + 10] = 6
    mem[d + 11] = 14
    mem[d + 14] = 0 -- skip LoadImage DMA for speed while still running full 0x80149734 font blit
    mem[d + 15] = 0
    active = true
  end)
  L.on_exec(0x8014A3BC, function()
    if not active then return end
    active = false
    for i = 0, 15 do mem[d + i] = last[i] end
    local it = items[index]
    L.log("TEXT " .. it.cover .. " " .. it.id)
    index = index + 1
    if index > #items then
      done = true
      L.log("CATALOG_DONE shared " .. #items)
    end
  end)
  L.on_frame(function()
    if done then L.stop() end
  end)
end
