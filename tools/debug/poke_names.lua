-- Draw NAME for every unit name and TERRAIN for every terrain label, without a rebuild (needs --debugger).
-- emu.py build/masmon_kids_en.cue --debugger --script tools/debug/warp.lua --var "SCENE='battle_unit_info'"
--        --script tools/debug/poke_names.lua --var "NAME='Yamata-no-Orochi'" --var "TERRAIN='Bus Stop'"
local mem = PCSX.getMemPtr()
local AT = 0x1C8F00                                      -- free, behind the code in tools/asm/latin.asm
L.on_exec(0x8014a780, function()
  local r = PCSX.getRegisters().GPR.n
  local text = mem[0x1E09DE] == 12 and TERRAIN or NAME   -- RECT height: terrain 12, names 11
  for i = 1, #text do mem[AT + i - 1] = text:byte(i) end
  mem[AT + #text] = 2
  L.log(string.format("NAME %d %06X %s", L.frame, r.ra % 0x200000, text))
  r.a0 = 0x80000000 + AT
end)
