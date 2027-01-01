; SLPS-01426. Retain the native control dispatcher, sound, draw and upload paths.
.psx
.open "SLPS_014.26", 0x800df800
.org 0x80149b48
    ; Load before the jump. A load in its delay slot is stale at lookup.
    lhu v0, 0x1c(s0)
    j lookup
    nop
.org 0x80149cac
    j advance
    lw v0, 0x18(s0)

; Terrain names: always upload the whole 48px field. The game took 8px per source byte, which cut English at six
; letters and left the tail of a longer name behind a shorter one. Draw them with the unit name's renderer below: an
; orb covers the field from pixel 45.
.org 0x8011242c
    addiu v0, zero, 12
.org 0x80112478
    jal 0x8014a780
.org 0x80112f90
    addiu v0, zero, 12
.org 0x80112fdc
    jal 0x8014a780
.org 0x801152a0
    addiu v0, zero, 12
.org 0x801152ec
    jal 0x8014a780
.org 0x80117444
    addiu v0, zero, 12
.org 0x80117490
    jal 0x8014a780

; Memory card save/load chapter label: draw "Ch." to the left of the chapter number
; ("Ch." at +56px, tens digit at +76px, ones digit at +84px).
.org 0x8011c960
    addiu a1, a1, 0x54
.org 0x8011c9a4
    addiu v0, v0, 0x38

; Last part of the retired level-1 kanji bitmap. Preserve full-width numbers.
.org 0x801c9000
.area 0x100
lookup:
    srl t0, v0, 8
    addiu t0, t0, -0x20
    sltiu t1, t0, 95
    beqz t1, original
    lui t2, 0x801c
    ori t2, t2, 0x9100
    sw t2, 0(s0)
    j 0x80149b84
    move v0, t0
original:
    j 0x80149b54
    addiu v0, v0, 0x7ec0
advance:
    lhu t0, 0x1c(s0)
    lw v1, 0x10(s0)
    srl t0, t0, 8
    addiu t0, t0, -0x20
    sltiu t1, t0, 95
    beqz t1, wide
    lbu a0, 0x25(s0)
    addiu a0, zero, 3
    j 0x80149cbc
    addiu v0, v0, 1
wide:
    j 0x80149cb8
    nop
.endarea
.org 0x801c9100
.incbin "latin.raw"

; Unit names (72x11) and terrain (48x12, 45px visible). Draw them in the 6px face when it fits, else in the 4px face.
; Terrain is centred between its two orbs, as the Japanese was. Names always upload the whole 72px field, which the
; game did only for eight bosses: it sized the rest at 4px per source byte.
; Use the supplied name even for the eight former tile-sheet overrides.
.org 0x8014a780
    j compact
    addiu sp, sp, -0x30
.org 0x801c8000
.incbin "compact.raw"
.org 0x801c8c00
.area 0x200
compact:
    sw ra, 0x28(sp)
    sw a0, 0x10(sp)
    move t2, a1
    move t1, zero
count:
    lbu v0, 0(a0)
    addiu a0, a0, 1
    addiu v0, v0, -32
    sltiu v0, v0, 95
    bnez v0, count
    addiu t1, t1, 1
    addiu t1, t1, -1            ; letters
    lui a3, 0x801e
    addiu a3, a3, 0x9d8
    addiu v0, zero, 15          ; white on transparent, as the original tiles
    sb v0, 0xc(a3)
    sb zero, 0xd(a3)
    lhu v0, 6(a3)
    addiu v1, zero, 12
    beq v0, v1, terrain
    move t9, zero               ; 4px face: indent in bytes
    addiu v0, zero, 18
    sh v0, 4(a3)
    b choose
    sltiu t7, t1, 13
terrain:
    sll v0, t1, 1
    addu v0, v0, t1
    addiu v1, zero, 23
    subu v0, v1, v0             ; (45 - (6n - 1)) / 2
    sltiu t7, t1, 8
    beqz t7, choose
    addiu v1, zero, 11
    sb v0, 8(a3)
choose:
    jal 0x80149690              ; clear the field. Leaves the t registers and a3 alone
    move a0, t2
    lw a0, 0x10(sp)
    beqz t7, small
    move a1, t2
    jal 0x80149734
    nop
    lui a3, 0x801e
    sb zero, 0x9e0(a3)          ; no indent for the next draw
    lw ra, 0x28(sp)
    nop
    jr ra
    addiu sp, sp, 0x30
small:
    lhu v0, 6(a3)
    addiu v1, zero, 12
    bne v0, v1, draw_small
    addiu v0, zero, 11
    subu v0, v0, t1             ; (44 - 4n) / 2 px, whole 4px steps
    srl v0, v0, 1
    sll t9, v0, 1
draw_small:
    addu a1, a1, t9
    lhu t3, 4(a3)
    lui t4, 0x801c
    sll t3, t3, 1
    ori t4, t4, 0x8000
    move t5, t3
next_letter:
    lbu t0, 0(a0)
    addiu a0, a0, 1
    addiu t0, t0, -32
    sltiu t1, t0, 95
    beqz t1, uploaded
    sll t0, t0, 5
    addu t0, t0, t4
    move t6, a1
    addiu t7, zero, 11
next_scan:
    lhu t8, 0(t0)
    addiu t0, t0, 2
    sh t8, 0(t6)
    addiu t7, t7, -1
    bnez t7, next_scan
    addu t6, t6, t3
    addiu t5, t5, -2
    bgtz t5, next_letter
    addiu a1, a1, 2
uploaded:
    j 0x8014aa30
    nop
.endarea
.close
