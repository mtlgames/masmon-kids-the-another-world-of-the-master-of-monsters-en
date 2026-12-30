"""Original six-pixel Latin face. Each base-32 digit is one five-bit scanline."""
import subprocess

from disc import ROOT


# ASCII order, space through tilde. Top bearing one row, baseline row 8.
ROWS = """
00000000 04444404 0aa00000 0aavavaa 04fke5u4 0pp248jj 0ckk8lid 04400000
02488842 08422248 004levl4 0044v440 000000448 0000v000 00000004 01122488
0ehjlphe 04c4444e 0eh1248v 0u11e11u 026aiv22 0vggu11u 06gguhhe 0v122488
0ehhehhe 0ehhf11c 00040004 000400048 00248g84 000v0v00 00842124 0eh12404
0ehlnlggf 0ehhhvhh 0uhhuhhu 0ehggghe 0uhhhhhu 0vgguggv 0vgguggg 0ehgnhhf
0hhhvhhh 0e44444e 071111he 0hikokih 0ggggggv 0hrllhhh 0hpljhhh 0ehhhhhe
0uhhuggg 0ehhhhle1 0uhhuikh 0fgge11u 0v444444 0hhhhhhe 0hhhhha4 0hhhhlla
0hha4ahh 0hha4444 0v1248gv 0e88888e 0gg88422 0e22222e 04ah0000 0000000v
08400000 000e1fhf 0ggmphhu 000fhggf 011djhhf 000ehvge 0368u888 000fhhhf1e
0ggmphhh 040c444e 020622222c 0ggjkojh 0c44444e 000ullll 000mphhh 000ehhhe
000uhhhugg 000fhhhf11 000mphgg 000fge1u 088u8887 000hhhhf 000hhha4 000hhlla
000ha4ah 000hhhhf1e 000v248v 03448443 04444444 0o44244o 0000di00
"""


def bitmap():
    glyphs = ROWS.split()
    assert len(glyphs) == 95
    out = bytearray()
    for code, rows in enumerate(glyphs, 32):
        assert 8 <= len(rows) <= 11 and (code == 32 or rows.strip("0")), chr(code)
        for digit in rows.ljust(11, "0"):
            out.extend((int(digit, 32) << 3, 0))
    return bytes(out)


SMALL = """
00000000 02222202 05500000 05757500 02346362 05112245 02522553 02200000
01244421 04211124 00527250 00027200 00000024 00007000 00000002 01112244
02555552 02622227 06112447 06112116 01555711 07446116 03446552 07112244
02552552 02553116 00020002 00020024 00124421 00070700 00421124 02511202
02557543 02555755 06556556 03444443 06555556 07446447 07446444 03444553
05557555 07222227 01111152 05566455 04444447 05777555 05577555 02555552
06556444 025555521 06556555 03442116 07222222 05555552 05555522 05555775
05522555 05552222 07112247 06444446 04442211 03111113 02500000 00000007
04200000 00061757 04465556 00034443 01135553 00025743 01272222 0003555316
04465555 02062227 0203222252 04455655 06222227 00057755 00065555 00025552
0006555644 0003555311 00035444 00034216 02272221 00055553 00055552 00055775
00055255 0005555316 00071247 01224221 02222222 04221224 00003500
"""


def compact():
    out = bytearray()
    assert len(SMALL.split()) == 95
    for rows in SMALL.split():
        assert 8 <= len(rows) <= 11
        for digit in rows.ljust(16, "0"):
            pixels = sum(15 << (4*i) for i in range(3) if int(digit, 8) & (4 >> i))
            out.extend(pixels.to_bytes(2, "little"))
    return bytes(out)


def install(tree):
    raw = tree / "latin.raw"
    raw.write_bytes(bitmap())
    tiny = tree / "compact.raw"
    tiny.write_bytes(compact())
    subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/asm/latin.asm",
                    "-erroronwarning"], cwd=tree, check=True)
    raw.unlink()
    tiny.unlink()
