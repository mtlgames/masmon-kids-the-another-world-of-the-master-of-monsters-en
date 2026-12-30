# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/latin.py` ROWS | Drawn for MasMon Kids | MIT, same as repository | yes | Shared renderer, 6px ASCII | 5px ink in native 11-row masks |
| `tools/latin.py` SMALL | Drawn for MasMon Kids | MIT, same as repository | yes | Battle HUD and unit list, 4px ASCII | 3px ink in 4bpp rows |
