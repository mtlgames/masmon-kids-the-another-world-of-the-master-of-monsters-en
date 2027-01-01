# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/latin.py` ROWS | Drawn for MasMon Kids | MIT, same as repository | yes | Shared renderer, 6px ASCII | 5px ink in native 11-row masks |
| `tools/latin.py` SMALL | Drawn for MasMon Kids | MIT, same as repository | yes | Unit names over 12 letters and terrain over 7, 4px ASCII | 3px ink in 4bpp rows |
| `fonts/LiberationSans-Regular.ttf`, `-Bold.ttf`, `-BoldItalic.ttf` | Liberation Fonts 2.1.5 | SIL OFL 1.1 (`fonts/Liberation-LICENSE.txt`) | yes | Mission cards, credits, title menu, news, spell alerts, map signs | Rendered to pixels by `tools/gfx.py` |
| `fonts/LilitaOne-Regular.ttf` | Google Fonts, 1.002 | SIL OFL 1.1 (`fonts/lilitaone-OFL.txt`) | yes | Master select headings | Rendered to pixels by `tools/gfx.py` |
| `fonts/Anton-Regular.ttf` | Google Fonts, 2.116 | SIL OFL 1.1 (`fonts/anton-OFL.txt`) | yes | `MASMON KIDS` logo | Reshaped and shaded by `tools/gfx_logo.py` |

Only the rendered pixels reach the disc; the font files stay in the repo with their licences.
