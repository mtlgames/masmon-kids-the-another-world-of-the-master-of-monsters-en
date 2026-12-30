-- Stress isolated UI fields on the narration screen. Use the game's own
-- 4bpp buffers, descriptor, font, and LoadImage; lay out 8 rows per plate.
-- emu.py --debugger --script tools/debug/warp.lua --var "SCENE='narration_ch1'"
--        --script tools/debug/fields.lua --var "FIELDS='.../fields.tsv'"
local mem = PCSX.getMemPtr()
local function r16(i) return mem[i] + mem[i+1]*256 end
local function w16(i,v) mem[i] = v%256; mem[i+1] = math.floor(v/256)%256 end
local function r32(i) return (r16(i) + r16(i+2)*65536)%0x200000 end
local function w32(i,v) w16(i,v); w16(i+2,math.floor(v/65536)) end
local fields = {}
for row in io.lines(FIELDS) do
  local id,w,raw = row:match("^(%S+)%s+(%d+)%s+(%x+)")
  fields[#fields+1] = {id,tonumber(w),raw}
end
-- Narration draws transparently over the previous frame. Start each plate
-- on its own black screen so no previous glyph can survive in the gaps.
local index, active, last, pending, hold = 1+8*(PLATE-1), false, {}, nil, 0
local d = 0x1e09d8
L.on_exec(0x8014a3a4, function()
  local f = fields[index]
  if not f then return end
  local dlg = r32(0x1e0864)
  local dst = r32(0x1e0530)
  for i=0,15 do last[i] = mem[d+i] end
  local off = 0x12000
  for b in f[3]:gmatch("%x%x") do mem[off]=tonumber(b,16); off=off+1 end
  w32(dlg+0x100,0x80012000)
  mem[dlg+0x117]=1
  mem[dlg+0x10e]=1
  for i=0,1535 do mem[dst+i]=0 end
  -- Only upload this field's own rectangle to the requested scanlines.
  w16(d+2, r16(d+2) + ((index-1)%8)*16)
  w16(d+4, f[2]/4)
  w16(d+6, 12)
  mem[d+10]=6; mem[d+11]=14; mem[d+14]=1; mem[d+15]=0
  active = true
end)
L.on_exec(0x8014a3bc, function()
  if not active then return end
  active = false
  for i=0,15 do mem[d+i]=last[i] end
  L.log("FIELD "..fields[index][1].." "..fields[index][2])
  if index%8==0 or index==#fields then
    pending=math.ceil(index/8)
    hold=6
    mem[r32(0x1e0864)+0x10e]=12
  end
  index=index+1
end)
L.on_frame(function()
  if pending then
    hold=hold-1
    if hold==0 then
      L.shot("fields"..pending..".png")
      pending=nil
      L.stop()
    end
  end
end)
