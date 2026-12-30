-- Try longer battle labels without a rebuild: movement in its 8-byte slots, every terrain name through its pointer.
-- emu.py build/masmon_kids_en.cue --script tools/debug/warp.lua --var "SCENE='battle_unit_info'"
--        --script tools/debug/poke_labels.lua --var "TERRAIN='Bus Stop'" --frames 2800 --shots 2250
-- Terrain is a 48px field (tools/asm/latin.asm fixes its upload width): eight 6px letters.
local mem = PCSX.getMemPtr()
local function put(at, text)
  for i = 1, #text do mem[at + i - 1] = text:byte(i) end
  mem[at + #text] = 2
end
local NAME = 0x1BA20C                                    -- retired kanji bitmap, free
L.on_frame(function()
  -- Only once the marker EXE ("[xx]" at both ends of the pool) is resident.
  if mem[0x1DFCE0] ~= 0x5B or mem[0x1DFCE3] ~= 0x5D or mem[0x1E00C8] ~= 0x5B or mem[0x1E00CB] ~= 0x5D then return end
  for at = 0x1DFCE0, 0x1DFD08, 8 do put(at, "Ninj|") end   -- movement, EXE 0x1004E0
  for at = 0x1E0100, 0x1E0128, 8 do put(at, "Wate|") end   -- movement, EXE 0x100900
  put(NAME, TERRAIN)
  for at = 0x1B4F74, 0x1B50D4, 4 do                        -- terrain pointers, EXE 0xD5774
    mem[at], mem[at + 1], mem[at + 2] = NAME % 256, math.floor(NAME / 256) % 256, math.floor(NAME / 65536)
  end
end)
