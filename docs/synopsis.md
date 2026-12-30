# Synopsis and who is who

Read from the Japanese script. `scripts:` lines feed `tools/batches.py chapters` (globs under `script/`, story order).
Speaker names per scene: `docs/speakers.txt`.

## Who is who
- **Kairi** (F): Captain of the Magic Knights of Lottite, daughter of the late Captain Holtz. Brave, earnest, a bit dry.
- **The four Holy Knights**, ancient heroes turned to stone. Kairi thaws each with the Oath Stone. **Bolt** (M), a cat
  of the Koshkat tribe, ends lines in ニャ. **Barl** (M), courteous, says 私 and です. **Reamer** (M), calm former
  Captain of the Magic Knights, elder brother of the sage Algar. **Crank** (M), rough and warm, says 俺.
- **Agnera** (M, 俺): Captain of the Magic Royal Guard who sides with Garude out of ideals, then regrets it. In Japan he
  works at a ramen shop and swears loyalty to Kairi. Comic punchbag of the second half.
- **Maureen** (F): priestess, devoted to Kairi. A nurse in Japan.
- **Anna and Mira** (F, twins): Priestesses of the Magic Star. Anna talks like a refined young lady (ですわ). Mira is blunt
  and energetic. Waitresses in Japan. Each holds one of two Magic Stars and they can talk to each other through them.
- **Dune** (M): heir of the sage Algar, formal and polite.
- **Garude** (M): Archmagus, head of the Sacred Spell Council, leads the rebellion for the "True World of Magic".
- **Reima** (M): Chancellor of Lottite and co-plotter; in Japan, Prime Minister Reima.
- **Enkel** (M): Dark General; Reima's security man in Japan. **Eclipse** (F): Reima's devoted aide, later his secretary.
  **Kiel** (M): beast master, a biker in Japan. **Gari** (M): puppeteer who controls people, laughs クヒヒヒ, oily politeness;
  a teacher in Japan. **Easel** (M): old hexer (ワシ, じゃ); company chairman in Japan. **Ragamarin** (F): vain magus.
- **Belle** (F): vain, lazy, free spirit who calls herself ベル様. Hostess in Japan. Fights the party for pride, then joins.
- **Barsa** (M): brutish battle mage; later a policeman. Laughs グヘヘ, slips into ギャ/グワッ. **Egsine** (F): demon master with
  a drawl (ねー) who laughs ククク. Both join the party.
- **Quattro** (M): pompous spellblade; his man **Strega** dies for him. Rice seller in Japan; goes mad with power and dies.
- **Freese** (F, "Boss"), **Escardu**, **Shadam** (M): dragoon mercenaries; yakuza in Japan. All die.
- **Yuko** (F): cheerful, blunt modern high-school girl. **Shuho** (M), her father, abbot of Aijoji, old-man speech
  (わし, じゃ), loves a drink. **Masami**, **Takeru**: pupils under Gari's control.

## Late reveals (don't give away early)
- **Agnera is possessed by Garude** from the moment the Hammer runs wild (chunk 23). Garude dissolved into him and stays
  hidden until chunk 65. Hint in chunk 55: Kairi wonders how Agnera knew that the Hammer overloaded. Keep his lines there
  evasive, no more.
- Crank arrived in Japan five years early, married and has a three-year-old daughter named after Kairi (chunk 49).
- Eclipse gives her life to start the Hammer (chunk 61).

## Chapter 1 The Holy Knights
Civil war. The king has Kairi thaw the Holy Knights. She frees Bolt, Barl and Reamer, pursued by Barsa, Agnera, Quattro,
Belle and Freese's dragoons, and takes a ship toward Hanan.
scripts: comd_00*.json comd_010.json comd_011.json

## Chapter 2 The Hammer of Garan
Dune tests Kairi. Gari holds the twins as puppets. Crank is thawed. Easel steals the Hammer during the siege. On Mt.
Iduel the Holy Knights try to seal the Hammer and it runs wild, swallowing everyone.
scripts: comd_012.json comd_013.json comd_014.json comd_015.json comd_016.json comd_017.json comd_018.json comd_019.json comd_020.json comd_021.json comd_022.json comd_023.json

## Chapter 3 Another World
Kairi wakes in modern Japan at Yuko's temple. Agnera works at a ramen shop. Gari runs Yuko's school. Bolt turns up as a
statue at the temple.
scripts: comd_024.json comd_025.json comd_026.json comd_027.json comd_028.json comd_029.json comd_030.json comd_031.json

## Chapter 4 The Prime Minister
The twins, Maureen, the brainwashing rally at the civic hall, a night at Belle's bar, Barl fights Escardu.
scripts: comd_032.json comd_033.json comd_034.json comd_035.json comd_036.json comd_037.json comd_038.json comd_039.json comd_040.json comd_041.json

## Chapter 5 Fallen Enemies
Bolt and Belle talk. Barsa and Egsine join. Quattro falls. Crank's family.
scripts: comd_042.json comd_043.json comd_044.json comd_045.json comd_046.json comd_047.json comd_048.json comd_049.json

## Chapter 6 The Hammer Recovered
Gari's last fight, Easel's offer and death, escape from the tower, Belle's duel, Reamer thawed in Shibuya.
scripts: comd_050.json comd_051.json comd_052.json comd_053.json comd_054.json comd_055.json comd_056.json comd_057.json

## Chapter 7 The Way Home
Enkel betrayed, Eclipse's sacrifice, the return to Lottite, Reima's end, Garude unmasked, Dune's mirror spell. Many lines
in comd_062 and comd_064 are alternatives: the game shows one per surviving companion.
scripts: comd_058.json comd_059.json comd_060.json comd_061.json comd_062.json comd_064.json comd_065.json comd_066.json comd_067.json

## Narration and battle events
data_prologue is not in story order: exe_0ECCE0 opens the game, then 0EC6AC, 0EC7B0 and 0EC7E8 (the Hammer runs wild);
0ECA14 is the bad ending. data_events are lines shouted in battle through the whole story, in story order after the
first eleven (a copy of comd_007).
scripts: data_prologue.json data_events.json data_treasure.json

## Retreat quotes
Lines when a unit falls or retreats, one set per stage. {knight} is the player's chosen leader.
scripts: chr_*.json
