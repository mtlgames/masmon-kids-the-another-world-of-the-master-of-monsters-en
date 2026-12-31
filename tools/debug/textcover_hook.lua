-- Lightweight text-coverage hook for MasMon Kids (PS1, SLPS-01426).
-- Logs "TEXT <hex>" for every unique string pointer passed to 0x80149734 (shared renderer)
-- or 0x8014A780 (battle-name renderer), matching build/strings.tsv for textcover.py.
-- Requires --debugger on PCSX-Redux.

local mem = PCSX.getMemPtr()
local function r32(a)
  local o = a % 0x200000
  return mem[o] + mem[o+1]*256 + mem[o+2]*65536 + mem[o+3]*16777216
end

local seen = {}

local function log_ptr()
  local ptr = PCSX.getRegisters().GPR.n.a0
  if ptr < 0 then ptr = ptr + 4294967296 end
  local key = nil
  if (ptr >= 0x80020000 and ptr < 0x80035000) or (ptr >= 0x800E0000 and ptr < 0x801E0800) then
    key = string.format("%08X", ptr)
  elseif ptr >= 0x80012000 and ptr < 0x80014000 then
    local cid = r32(0x80012000)
    if cid >= 7 and cid <= 74 then
      local idx = cid - 7
      local off = ptr - 0x80012000
      key = string.format("%08X", 0x10000000 + idx * 65536 + off)
    end
  end
  if key and not seen[key] then
    seen[key] = true
    L.log("TEXT " .. key)
  end
end

L.on_exec(0x80149734, log_ptr)
L.on_exec(0x8014A780, log_ptr)
