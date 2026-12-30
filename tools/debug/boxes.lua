-- Use with emu.py --debugger --script tools/debug/warp.lua --script tools/debug/boxes.lua
local seen = {}
local mem = PCSX.getMemPtr()
local function trace()
    local r = PCSX.getRegisters().GPR.n
    local d = 0x1e09d8
    local function word(a) return mem[a]+256*mem[a+1] end
    local ptr = r.a0 % 0x200000
    local key = string.format("%06X %dx%d +%d,%d step%d,%d", r.ra%0x200000,
        word(d+4)*4, word(d+6), mem[d+8], mem[d+9], mem[d+10]*2, mem[d+11])
    local code = mem[d+15] == 1 and "type" or string.format("%06X", ptr)
    if seen[key..code] then return end
    seen[key..code] = true
    local b = {}
    for i=0,63 do
        local byte = mem[ptr+i]
        b[#b+1] = string.format("%02x", byte)
        if byte == 2 or byte == 0 then break end
    end
    L.log(string.format("BOX %d %s %06X %06X %s", L.frame, key, ptr, r.a1%0x200000, table.concat(b)))
end
L.on_exec(0x80149734, trace)
L.on_exec(0x8014a780, trace)
