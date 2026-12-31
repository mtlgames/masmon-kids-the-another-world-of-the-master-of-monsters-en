# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2027-01-01 playtest - masmon_kids_en.cue sha1 58581343556c
Evidence: `work/playtest/ch1-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in 38888f6f: shifted `goal` style `y_off=-1` in `tools/gfx.py` so lowercase descenders land within the GPU sprite height; verified on `work/qa/p9_verify/fix_card00/f001380.png`) step 0037-0040 - text - Mission 00 Objectives screen - bottom row of lowercase `g` glyph is clipped so `g` reads like `q` with a stray pixel underneath - "Defeat Egsine!" / "Move Kairi in front of the Holy Knight!" / "Defeat 11 of Egsine's summoned monsters!"

## 2027-01-01 playtest - masmon_kids_en.cue sha1 58581343556c
Evidence: `work/playtest/ch2-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in 38888f6f: swapped chapter label and digit X offsets at `0x8011C960` / `0x8011C9A4` in `tools/asm/latin.asm` so load/save slots display `Ch.  6` / `Ch. 31`; verified on `work/qa/p9_verify/fix_load6_open/final.png` and `fix_load31_open/final.png`) step 0011 - wording - Memory Card Load screen - chapter number appears before the label in Japanese order with no space (`6Ch.` instead of `Ch. 6`) - "6Ch."

## 2027-01-01 playtest - masmon_kids_en.cue sha1 58581343556c
Evidence: `work/playtest/ch4-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in 38888f6f: widened `exe_001E54` in `script/rdata_ui.json` to `"Yes         No{end}"` so the red selection cursor clears `No`; verified on `work/qa/p9_verify/fix_yesno3/final.png`) step 0055 - text - Battle Save prompt - selection cursor triangle overlaps the 'N' of 'No' (cursor aligns cleanly to the left of 'Yes' in step 0056, so 'No' is placed too far left for the second cursor X offset) - "Save to this slot?" / "Yes  No"

## 2027-01-01 playtest - masmon_kids_en.cue sha1 58581343556c
Evidence: `work/playtest/ch5-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in 38888f6f: same `exe_001E54` fix as Battle Save above) step 0075 - text - Battle 21 Dismiss confirmation - red selection arrow overlaps and partially obscures the "N" in "No" - "Dismiss this unit? / Yes / No"
- [x] (fixed in 38888f6f: patched duplicate `safety` TIM at `MAP.BIN @ 0x387000` in `tools/gfx.py` and documented in `docs/re/graphics.md`; full-disc scan confirmed no other unpatched TIM duplicates; verified on `work/qa/p9_verify/fix_b21/final.png`) step 0049-0052 - text - Battle 21 3D map textures - untranslated Japanese construction signage left on the green wall and yellow barricades (not listed among standing non-bugs) - "安全第一"
- [x] (fixed in 38888f6f: changed cards 20 and 21 in `gfx/cards.tsv` to `Holy Knight,|Prepare to Die|(Part 1)/(Part 2)` per `glossary.md`; verified on `work/qa/p9_verify/fix_card20/f001180.png`) step 0046 - wording - Mission 20 title card - attaches "-dono" to a title alone ("Holy Knight-dono"); verify against glossary convention where title-alone forms like 聖騎士様 drop the honorific -> "Holy Knight" - "Holy Knight-dono, Prepare to Die (Part 2)"

## 2027-01-01 playtest - masmon_kids_en.cue sha1 58581343556c
Evidence: `work/playtest/ch6-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: synthetic test-save artifact — book ID `0` (`pre_013154`) is the game's blank sentinel entry while real spellbooks start at ID `1`; `--books 0:9,...` in the synthetic playtest save injected sentinel ID `0`, which never occurs in real gameplay) step 0033-0034 - text - Prep Screen (`Books -> Equip -> Barsa`) - Top row of the bottom spellbook list displays an orphan dark orb icon with a blank name and blank count above `Demon Drool Tome` (whereas `Books -> Examine` at step 0039 starts directly on `Demon Drool Tome` with no blank row), and pressing `circle` on `Equip` does not enter the list - `[dark orb] / Demon Drool Tome [dark orb] 9 x / Divine Tear Tome [white orb] 9 x / Divine Cure Tome [white orb] 9 x`
- [x] (fixed in 38888f6f: updated card 25 in `gfx/cards.tsv` to `Rescue the salarymen|and defeat Gari!`; verified on `work/qa/p9_verify/fix_card25/f001380.png`) step 0052 - wording - Mission 24 Objectives - Singular "the salaryman" and sequential "then" conflict with the pre-battle dialogue and battlefield (there are four `Masatomi` salarymen on the map, and Kairi says at step 0017 "be careful not to lay a hand on them! If we beat Gari, they'll all come back to their senses!!") - "Rescue the salaryman, then defeat Gari!"

## 2027-01-01 playtest - masmon_kids_en.cue sha1 58581343556c
Evidence: `work/playtest/credits/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: matches original Japanese game — `work/qa/tour_jp/ui_credits_02.png` shows `ＢＧデザイン` identically left-offset above `chihiro 6`, hardcoded by the game's credits sprite table) step 0002 - text - Ending Credits (`work/playtest/ending/credits/0002.sheet1.png` f001200) - "Backgrounds" role header is misaligned far left of horizontal center (ending before screen midpoint) while "chihiro 6" underneath is centered - "Backgrounds / chihiro 6"
- [x] (waived: matches original Japanese game — `work/qa/jp_audit/jp_cred_check3.png` shows `Ｂ．Ｇ．Ｍ． / Sound Effects` identically left-offset above `サウンドデザイン` / `斎藤 明達`, hardcoded by the game's credits sprite table) step 0003 - text - Ending Credits (`work/playtest/ending/credits/0003.sheet1.png` f001440) - "Music / Sound Effects" header is shifted slightly left of center relative to "Sound Design" and "Akisato Saito" below it (its right edge aligns with "Sound Design" rather than centering) - "Music / Sound Effects / Sound Design / Akisato Saito"
