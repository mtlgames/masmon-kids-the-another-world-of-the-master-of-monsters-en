# Graphics-text survey (Phase 1)

All TIM assets across all `.BIN` archives were extracted, deduplicated by SHA-1, checked with `ocr_jp.py`, and visually inspected via labeled contact sheets and full-resolution PNGs (`work/recon_gfx/`). Every entry below is **verified** directly from extracted TIMs (offsets are byte offsets within each `.BIN` file; all TIMs are uncompressed).

Per `docs/decisions.md` (D3, D5):
- **All UI/menu/banner/card/overlay/credits graphics text is in scope** for English redraws (Phase 6) and re-import through the build (Phase 7).
- **Title logo (`マスモンKIDS`)**: redraw as `MASMON KIDS` (or keep original only if deemed canonical — note `OTH.BIN[000]` already renders `MASUMON-KIDS` and `SEL.BIN[087]` carries the official English subtitle `The Another World of The Master of Monsters`).
- **Diegetic 3D map textures** (storefronts/signs in modern-Japan stages of `MAP.BIN`) are documented separately below; decide per item whether to redraw or leave as setting flavour.

---

## 1. UI, Menu, Battle HUD, Title, and Dialog TIMs (in scope — high priority)

| File | TIM idx | Offset | Size / BPP | VRAM (x,y) | Screen / Role | Japanese text to redraw | Notes / Duplicates |
|---|---:|---:|---|---|---|---|---|
| `OTH.BIN` | `000` | `0x003000` | 256×256 4bpp | (576, 256) | Mission start/clear/game-over & pause menu | `章の始めから`, `データロード`, `終了する`, `データロード` (header) | English already present: `START MISSION`, `COMPLETE!`, `GAME OVER`, `STAGE BONUS`, `MASUMON-KIDS` |
| `OTH.BIN` | `001` | `0x00B800` | 256×256 4bpp | (832, 0) | **Main battle/HUD UI atlas** | `セーブ`, `ロード`, `メモリーカード１`, `メモリーカード２`, `ターンスウジ`, `リトライ`, `魔法` (×2), `コンフィグ`, `マヒ`, `ミス`, `どく`, `宝珠`, `ユニット`, `マップ`, `部隊` (×2), `移動` (×2), `呪文` (×2), `攻撃` (×2), `情報`, `召喚` (×2), `設定`, `送還` (×2), `待機`, `陸上`, `水上` (×2), `水中`, `心霊`, `空中`, `低空`, `高空`, `地上` (×2), `石`/`混`/`睡`/`盲`/`麻`/`毒` status badges, mini `マスモンKIDS` logo | **EXACT DUPLICATE** in `SEL.BIN[088]` (`0x1BE800`) — patch BOTH copies identically! |
| `SEL.BIN` | `088` | `0x1BE800` | 256×256 4bpp | (832, 0) | Main battle/HUD UI atlas (copy 2) | Same as `OTH.BIN[001]` | Exact byte-identical copy of `OTH.BIN[001]` |
| `SEL.BIN` | `085` | `0x1A0000` | 320×100 8bpp | (320, 0) | **Title screen logo** | `マスモンKIDS` | Red/yellow/silver logo over title artwork |
| `SEL.BIN` | `087` | `0x1BB000` | 256×96 4bpp | (320, 256) | **Title menu & sound options** | `はじめから`, `つづきから`, `サウンド`, `メモリーカードがありません`, `ステレオ`, `モノラル` | Verified NOT drawn by `0x80149734`. Keeps `© SystemSoft Co. © 1998 TOSHIBA EMI` & English subtitle |
| `SEL.BIN` | `090` | `0x1DA000` | 120×64 4bpp | (512, 0) | Save confirmation dialog | `セーブしますか？`, `はい`, `いいえ` | |
| `SEL.BIN` | `045` | `0x034800` | 256×256 4bpp | (320, 256) | Master/character select UI | `マスターをえらんでネ！`, `キャラをえらんでネ！`, `セレクト中`, `人あと`, `よろしいですか？`, `はい`, `いいえ` | |
| `SEL.BIN` | `046` | `0x03D000` | 256×256 4bpp | (384, 256) | **15 Master names + status box** | `カイリ`, `アグネラ`, `アンナ`, `モーリン`, `バーサ`, `エグシーヌ`, `ミラ`, `ベル`, `デューン`, `ボルト`, `バール`, `リーマー`, `クランク`, `有子`, `衆法` | Keeps English `L/N/C`, `LV./EX./HP./PW./MG./RE.` |
| `PRE.BIN` | `080` | `0x188000` | 256×256 4bpp | (320, 0) | Prep UI frame + logo | `マスモンKIDS` (bottom-left) | |
| `PRE.BIN` | `081` | `0x190800` | 256×256 4bpp | (320, 256) | **Prep/camp menu buttons** | `呪文書`, `ショップ`, `出撃`, `装備` (×2), `調べる`, `捨てる`, `外す`, `呪文書` tabs (active/inactive) | |
| `PRE.BIN` | `085` | `0x1B5000` | 256×256 4bpp | (768, 0) | **Shop menu buttons** | `宝珠` (lit/dim), `呪文書` (lit/dim), `買う` (lit/dim), `売る` (lit/dim), `出る` | |
| `PRE.BIN` | `087` | `0x1C6000` | 256×256 4bpp | (704, 0) | Spellbook item bar | `呪文書`, `ロッパー＋２`, `2回` | Check in-game how much of this bar is live vs template |
| `PRE.BIN` | `088` | `0x1CE800` | 256×256 4bpp | (832, 256) | **Shopkeeper dialogue & labels (sheet 1)** | `買う`, `売る`, `宝珠`, `呪文書`, `合計で`, `ショップを出る`, `どちらかしら？`, `いらっしゃいまーせ！`, `になるけど`, `どれがいいかしら？`, `はい`, `この宝珠でいいの？`, `いいえ`, `いくつ欲しいの？`, `いいかしら？`, `まいどあり〜！`, `で買い取るけど`, `この呪文書でいいの？`, `いまの所持金だと個`, `買えるけど、いくつ欲しいの？`, `お金、足りないわよ！`, `どの宝珠を売りたいの？`, `この宝珠は買い取れないわよ` | All shopkeeper lines are pre-rendered TIM graphics! |
| `PRE.BIN` | `089` | `0x1D7000` | 256×256 4bpp | (768, 256) | **Shopkeeper dialogue (sheet 2)** | `いくつ売りたいの？`, `どの呪文書を売りたいの？`, `この宝珠は買えないわよ` | |

---

## 2. Story / Magic Alert Overlays (in scope — high priority)

| File | TIM idx | Offset | Size / BPP | VRAM (x,y) | Role | Japanese text to redraw |
|---|---:|---:|---|---|---|---|
| `EVE.BIN` | `277` | `0xB9B800` | 256×88 4bpp | — | **TV News Bulletin event overlay** | `《ニュース速報》` / `本日、午後１時４８分頃、首相官邸で大きな爆発があり、首相官邸は全壊、嶺間首相と首相秘書官が行方不明、警備員、通行人ら、１３人が怪我の模様。` |
| `MAG.BIN` | `003` | `0x04C000` | 256×256 4bpp | (576, 256) | **Earthquake / Tsunami spell alert overlays** | `〈地震速報〉`, `〈津波速報〉`, `ただ今、この地域で`, `ただ今、史上最大の`, `津波が発生中!`, `地震が発生中!` (top-right quadrant of VFX atlas) |

---

## 3. Mission Title & Clear-Condition Cards (`MISTAI.BIN`, 36 TIMs — all in scope)

Every TIM in `MISTAI.BIN` (`000`–`035`, 256×256 4bpp, VRAM `(320, 0)`, 17 sectors = `0x8800` bytes each) is a mission title card with `Mission:XX クリア条件:`, yellow italic title, white clear conditions, and bottom sprites. Generate programmatically in Phase 6/7 for uniform typography!

| idx | Offset | Mission | Title | Clear Condition(s) |
|---:|---:|---|---|---|
| `000` | `0x000000` | 00 | 聖騎士解凍 | エグシーヌを撃退せよ！ / or / 聖騎士の前にカイリを進撃させよ！ / or / エグシーヌの召喚モンスターを11体撃破せよ！ |
| `001` | `0x008800` | 01 | 追撃 | バーサを撃退せよ！ |
| `002` | `0x011000` | 02 | 第２の聖騎士 | アグネラを撃退せよ！ / or / 聖騎士の前にカイリを進撃させよ！ |
| `003` | `0x019800` | 03 | 挟撃 | クアトロ、ストレイガを撃退せよ！ |
| `004` | `0x022000` | 04 | 第３の聖騎士 | ベルを撃退せよ！ / or / 聖騎士の前にカイリを進撃させよ！ |
| `005` | `0x02A800` | 05 | 海へ！ | フリースを撃退せよ！ / or / カイリ、聖騎士を乗船させよ！ |
| `006` | `0x033000` | 06 | ダーナの賢者 | デューンを撃退せよ！ |
| `007` | `0x03B800` | 07 | 最後の聖騎士 | 20ターン以内にガリを撃退せよ！ |
| `008` | `0x044000` | 08 | 火急 | アンナを撃退せよ！ / or / モンスターを全滅させよ！ |
| `009` | `0x04C800` | 09 | ロッタイト陥落 | 国王、王女を救出し、ラガマリンを撃退せよ！ |
| `010` | `0x055000` | 10 | 魔の山 | エンケルを撃退せよ！ |
| `011` | `0x05D800` | 11 | ガランの鉄槌 | 4人の聖騎士を鉄槌の周囲に集結させよ！ |
| `012` | `0x066000` | 12 | 転移者 | エグシーヌを撃退せよ！ |
| `013` | `0x06E800` | 13 | 魔法 | マサミを撃退せよ！ |
| `014` | `0x077000` | 14 | 侵食 | タケルを撃退せよ！ |
| `015` | `0x07F800` | 15 | 聖騎士再復活ス | クアトロを撃退せよ！ |
| `016` | `0x088000` | 16 | 魔力の存在 | アンナ、またはミラを撃退せよ！ |
| `017` | `0x090800` | 17 | 突入 | モーリンを撃退せよ！ |
| `018` | `0x099000` | 18 | 力 | キールを撃退せよ！ |
| `019` | `0x0A1800` | 19 | 乱闘 | ベルを撃退せよ！ |
| `020` | `0x0AA000` | 20 (前編) | 聖騎士殿、死んでもらいやす（前編） | バールを救出し、エスカルドゥを撃退せよ！ |
| `021` | `0x0B2800` | 20 (後編) | 聖騎士殿、死んでもらいやす（後編） | フリース、シャダムを撃退せよ！ |
| `022` | `0x0BB000` | 21 | 追撃ふたたび | バーサ、またはエグシーヌを撃退せよ！ |
| `023` | `0x0C3800` | 22 | 闇の中 | クアトロを撃退せよ！ |
| `024` | `0x0CC000` | 23 | 夜霧の聖騎士 | ミラ、クランクを救出し、ラガマリンを撃退せよ！ |
| `025` | `0x0D4800` | 24 | 反撃 | サラリーマンを救出し、ガリを撃退せよ！ |
| `026` | `0x0DD000` | 25 | 鉄槌奪還 | イーズルを撃退せよ！ |
| `027` | `0x0E5800` | 26 | 脱出 | エスカルドゥを撃退せよ！ / or / 爆発に巻き込まれる前に、仲間をエレベーターにのせよ！ / or / カイリ、仲間をエレベーターにのせよ！ |
| `028` | `0x0EE000` | 27 | 待ち合わせの聖騎士 | ベルを撃退せよ！ |
| `029` | `0x0F6800` | 28 | 暗雲 | エンケルを撃退せよ！ |
| `030` | `0x0FF000` | 29 | 命 | 16ターン以内に、カイリ、仲間を鉄槌のフィールド内に移動させよ！ |
| `031` | `0x107800` | 30 (v1) | 帰還 | 16ターン以内に有子、クランクを鉄槌のフィールド内に移動させよ！ |
| `032` | `0x110000` | 30 (v2) | 帰還 | 16ターン以内に有子を鉄槌のフィールド内に移動させよ！ |
| `033` | `0x118800` | 30 (v3) | 帰還 | 16ターン以内にクランクを鉄槌のフィールド内に移動させよ！ |
| `034` | `0x121000` | 30 (v4) | 帰還 | レイマーを撃退せよ！ |
| `035` | `0x129800` | 31 | フィードバック | ガルードを撃退せよ！ |

Card layout: the overlay routine at `0x80177DAC` cuts each card out of its sheet by a record in the EXE. 36 pointers sit at
`0x800E594C`; a record is the number of conditions (+0), the title's slice (+2), then one 6-byte slice per condition and,
with two or more, one for `or`. Bytes 2-4 of a slice are top row, width-1 and height-1. `tools/gfx.py` `card()` rewrites
them to fit the English. Read from the code; **not yet seen running with the new values** (phase 7).

Two sheets hold a condition the original never draws: their records (EXE file offsets `0xEE6DC` and `0xEE86C`) count one
and two conditions. `card()` keeps those counts and clears the unused art, so nothing is missing in play:

| Card | Unused Japanese | English, if it is ever needed |
|---|---|---|
| `008` | モンスターを全滅させよ！ | Defeat all monsters! |
| `027` | カイリ、仲間をエレベーターにのせよ！ | Get Kairi and her allies onto the elevator! |

---

## 4. Pre-rendered Monster Roster Name Sheets (`SEL.BIN` 34 TIMs + `PRE.BIN` 33 TIMs — all in scope)

Both `SEL.BIN` (character/monster select screen) and `PRE.BIN` (prep screen) store per-stage/per-master summonable monster lists as pre-rendered 256×256 4bpp TIMs:
- **`SEL.BIN[048..081]`** (`0x04E000..0x166800`, 34 TIMs, 17 sectors = `0x8800` B each, VRAM `(576, 256)`): monster icon + `[L]/[N]/[C]` alignment badge + katakana monster name (3–15 monsters per sheet; `078` at `0x14D000` is a placeholder `モンスターモンスタ1..9`).
- **`PRE.BIN[047..079]`** (`0x06F800..0x17F800`, 33 TIMs, 17 sectors = `0x8800` B each, VRAM `(576, 0)`): white katakana monster names on blue rows (same 33 stage/master pools as `SEL.BIN` minus the `078` placeholder).
- **Phase 6/7 strategy:** Because all 67 sheets draw from the same ~124-monster glossary in fixed grid slots, build a single programmatic generator that clears each name cell and renders the glossary English name consistently across both `SEL.BIN` and `PRE.BIN`.

---

## 5. Ending & Credits (`END21.BIN` — in scope per D3)

| idx | Offset | Size / BPP | VRAM (x,y) | Content |
|---:|---:|---|---|---|
| `001` | `0x008800` | 256×256 4bpp | (832, 0) | Credits sheet 1: `「マスター・オブ・モンスターズ」`, `©System Soft co.`, `©1998 TOSHIBA EMI`, `ここまひ with 赤い靴CLUB`, staff names (`佐々木 誠毅` .. `高木 道雅`, `スタジオ雲雀`, `遠藤 正明`, etc.) |
| `002` | `0x011000` | 256×256 4bpp | (896, 0) | Credits sheet 2: staff names (`工藤 直之` .. `岡部 雅人`), `YOUMEX STUDIO`, `「 Wild Wind 」`, `「 Stray Night's Courage 」`, `東芝EMI株式会社` |
| `003` | `0x019800` | 256×256 4bpp | (960, 0) | Credits sheet 3: Japanese role headings (`原作`, `キャラクターデザイン`, `企画原案`, `企画・シナリオ`, `ＢＧデザイン`, `作曲：`, `作詞：`, `編曲：`, `歌：`, `プログラマー`, `ディレクター`, `プロデューサー`, `(ポールトゥウィン)`, `ＣＤ番号 ＴＹＤＹ－２１１３`, etc.) |
| `004` | `0x022000` | 256×256 4bpp | — | `YOKOHAMA DYNAMITE` studio logo (already English) |
| `029` | `0x126800` | 320×240 8bpp | — | `END` screen (already English) |

*(Remaining `END21.BIN` TIMs `000` and `005..028` are orb sprites and ending illustrations with no text.)*

---

## 6. Diegetic 3D Map Textures (`MAP.BIN`, modern-Japan stages)

Environmental textures in 3D maps (all 256×256 4bpp). All legible Japanese is redrawn in English (D10):
- `MAP.BIN[002]` (`0x043800`): `公園` = `PARK`
- `MAP.BIN[024]` (`0x215000`): **kept.** Phase 1 read a `神社` plaque here; at 6x it is a blurred stone carving that isn't legible in Japanese either.
- `MAP.BIN[033]` (`0x2C9000`): `間守門駅` = `Masmon Station`, `通行止め` under the round road sign = `NO ENTRY` (+ English parodies `SIMLARK`, `Denny'm`)
- `MAP.BIN[037]` (`0x320800`): **`嶺間首相と未来を考える`** = `Our Future with Prime Minister Reima`, `禁煙` = `SMOKE FREE`, `赤坂園` = `AKASAKA` (phase 1 read 禁煙 as 非常口)
- `MAP.BIN[039]` (`0x35A000`, duplicate at `0x387000`): `安全＋第一` = `SAFETY + FIRST`, `安全`, `第一` = `SAFETY`, `FIRST`
- `MAP.BIN[044]` (`0x3D0000`): `構内徐行` = `GO SLOW` (phase 1 misread it as 横内銀行; the `UR` board is a blur)
- `MAP.BIN[049]` (`0x473800`): `セール` = `SALE`, `ーゲン` (tail of バーゲン) = `DEALS`
- *(English-only map signs: `034` `Bomb`/`9870`, `035` `JEEP`/`TANAKA`/`9870`, `036` `CITY HALL`, `038` `Bar`/`Cafe`.)*

---

## 7. FMV & XA Audio Streams
- **`TO.STR`** (7.4 s): Toshiba EMI spinning particle logo — English only, no translation needed.
- **`MOV.STR`** (80.9 s): Opening anime FMV with Masaaki Endoh vocal theme song (*Wild Wind*). Visual inspection of sampled frames (`work/qa/recon_fmv/`) confirmed **no burned-in Japanese credits or lyrics** (only one brief diegetic rice-shop background sign `米店`, above the shop and on the right in `f004400.png`: **kept**, D12). Note: re-encoding `MOV.STR` to burn song subtitles carries ~24 MB into the xdelta patch (over `patchaudit.py`'s 16 MB `MAX_CARRY_MB` threshold — would require an explicit owner decision or runtime subtitle overlay).
- **`END.XA`** (95 MB, Mode 2 Form 2, file 1 ch 0/1): Audio streams (ending song *Stray Night's Courage* / BGM/voices; inspect channels during Phase 2/6 if voiced dialogue exists).
