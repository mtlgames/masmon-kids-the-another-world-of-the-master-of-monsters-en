-- Try longer battle labels in their 8-byte slots without a rebuild.
-- emu.py build/masmon_kids_en.cue --script tools/debug/warp.lua --var "SCENE='battle_unit_info'"
--        --script tools/debug/poke_labels.lua --var "TERRAIN='Bridg|'" --frames 2800 --shots 2250
-- The upload rectangle is 8px per string byte: a 7-byte terrain name overwrites the HUD icons beside it in VRAM.
local mem = PCSX.getMemPtr()
local function put(at, text)
  for i = 1, #text do mem[at + i - 1] = text:byte(i) end
  mem[at + #text] = 2
end
L.on_frame(function()
  -- Only once the marker EXE ("[xx]" at both ends of the pool) is resident.
  if mem[0x1DFCE0] ~= 0x5B or mem[0x1DFCE3] ~= 0x5D or mem[0x1E00C8] ~= 0x5B or mem[0x1E00CB] ~= 0x5D then return end
  for at = 0x1DFCE0, 0x1DFD08, 8 do put(at, "Ninj|") end   -- movement, EXE 0x1004E0
  for at = 0x1E0100, 0x1E0128, 8 do put(at, "Wate|") end   -- movement, EXE 0x100900
  for at = 0x1DFE10, 0x1E00C8, 8 do put(at, TERRAIN) end -- terrain, EXE 0x100610
end)
