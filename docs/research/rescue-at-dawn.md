# Rescue at Dawn, the missing tenth mission

**Spoilers for the released ending and unused dialogue.** Both US GameCube
discs retain a name, loading art, objectives and dialogue for a rescue at a
POW camp in the Philippines. The campaign stops at *Supercarrier Sabotage*.
Neither disc contains the level archive the game would look for to start
*Rescue at Dawn*.

The most specific link between the unused story and a shipped level is a car
scene. Shima orders someone put in a car in dialogue row 41. Inside co-op
*Singapore Sling*, an animation path names Donny getting into a car with his
hands tied. The two records agree on the action. No surviving scene script
we found shows whether the game would have played them together.

[Reproduce the checks](#reproduce-the-checks) · [Campaign route](#why-the-menu-cannot-launch-it) ·
[Story evidence](#what-the-text-preserves) · [Asset reuse](#where-the-animation-names-survive) ·
[Alarm audit](#what-the-alarm-code-can-tell-us)

## What was announced

| Date | Evidence | What it establishes |
| --- | --- | --- |
| March 3, 2003 | [EA announcement reproduced by Nintendo World Report](https://www.nintendoworldreport.com/news/8353/ea-announces-medal-of-honor-rising-sun) | EA described Joe ultimately rescuing his brother from a Japanese POW camp in the Philippines. The announcement covered GameCube, PS2 and Xbox. |
| September 2003 | [Official U.S. PlayStation Magazine, issue 72](https://reetroz.com/issue/official-us-playstation-magazine-72?p=93), printed p. 85, “The War Map” (viewer p. 93) | The map identifies the carrier as Mission Nine and the Cabanatuan camp assault as Mission Ten. The latter describes rescuing American POWs. This is a preview, with no claim that the page shows a playable GameCube build. |
| November 11, 2003 | [EA shipping announcement reproduced by Nintendo World Report](https://www.nintendoworldreport.com/pr/9123/rising-sun-now-available) | The campaign description omits the rescue. The release gives no reason or date for the change. |

The March announcement supplies the brother rescue, the magazine supplies
the number and place, and the retail files supply the title. These sources
do not establish the date of an internal decision, how much of the map EA
built, or whether a particular deadline, hardware limit or sequel plan caused
the cut.

## Reproduce the checks

Use Python 3.9+ without `-O`, and your own **US GR8E69 revision 0** discs.
From the repository root, set both paths in the same shell. The verified
inputs here were an uncompressed NKit v01 Disc 1 and a GameCube CISO Disc 2
with a 2 MiB block map. See [input requirements](../Build.md#check-the-input)
and the [disc comparison](../initial-audit.md#disc-comparison).

```sh
export MOHRS_DISC1="/path/to/Disc 1.nkit.iso"
export MOHRS_DISC2="/path/to/Disc 2.ciso"
python3 tools/import_disc.py "$MOHRS_DISC1"
python3 -m unittest discover -s tests -p 'test_rescue_at_dawn.py' -v
```

Expect **10 tests passing with no skips**. Without both variables only the
three synthetic reader tests run. The [importer](../../tools/import_disc.py)
writes four verified executables under ignored `orig/GR8E69/`. The
[checks](../../tests/test_rescue_at_dawn.py) use the existing
[disc reader](../../tests/mac_port/disc.py) to verify both disc numbers, game
IDs, revisions and complete `MOH3RDVD.ELF` copies against the
[pinned target](../../config/GR8E69/target.json). No compiler, emulator or
network is needed. No disc is modified and no assets are exported.
Executable identity alone cannot authenticate every byte of a disc.

For a manual spot check, print the row IDs and offsets of interest locally.
All row numbers below start at **zero**. Archive offsets refer to bytes from
the beginning of the named VIV, independent of the disc container.

```sh
PYTHONPATH=tests python3 - <<'PY'
import os
from test_rescue_at_dawn import Disc, archive, digest, english, load_target, read

_, elf = load_target()
disc = Disc(os.environ["MOHRS_DISC1"], 1, elf.data)
files = archive(read(disc, "DATA/LOCALIZE/1.viv"))
rows = english(files, "1", "1_10")
for index in (3, 25, 37, 41, 47, 52, 55):
    print(index, *rows[index])
level = read(disc, "DATA/5/5_5/level.viv")
record = archive(level)["M10L_012.aso"]
print(hex(level.index(record)), len(record), digest(record))
PY
```

The last line should show `0xf7e40`, `2280` and the SHA-256 below.
The repository includes only measurements and focused identifiers.
It omits game images, transcripts and magazine scans.

## Why the menu cannot launch it

The game uses a **mode and stage** pair. Its single-player mode is 1 and
co-op is 5. “Mission 10” here means the internal stage ID and the magazine's
numbering. Simply counting playable chapters is misleading.

1. [The level handler](../../src/frontend/handler_levelmenu_ctor.cpp) still
   recognizes `Level10.fng` and `CoopLevel10.fng`. The
   [co-op handler](../../src/frontend/handler_coop_level_start.cpp) recognizes
   `Select Coop Level 10`. Both package names occur in the retail executable.
   Neither package is a member of `DATA/SHELL/shell.viv` on either disc.
2. [The map overlay](../../src/frontend/handler_map_overlay.cpp) walks
   `s_nextLevel` from index 1 until zero. The 12 initial bytes at
   [0x802c5c90](../../config/GR8E69/handler_map_overlay.json) in the pinned
   ELF (file offset `0x290af0`) are `00 0b 03 04 05 07 00 08 09 00 00 02`.
   The handler writes 9 or 0 at index 8 according to mode. The resulting
   chains match the available menu packages.

   | Mode | Map order |
   | --- | --- |
   | Single-player | 1 → 11 → 2 → 3 → 4 → 5 → 7 → 8 → 9 → end |
   | Co-op | 1 → 11 → 2 → 3 → 4 → 5 → 7 → 8 → end |

   Slot 11 is *Pearl Harbor*. Slot 6 also has a name, *Escape from Wharf
   Village*, despite the jump from 5 to 7. A title alone cannot prove a
   stage shipped.
3. [DoBeatTheLevelDuties](../../src/shell/gamesettings_activatecheatnamed_beatthelevel.cpp)
   handles stage 9 before the general increment and sets the next pair to
   `1_16`. [The outro](../../src/frontend/handler_pause_outro_events.cpp)
   hides Continue for `1_9` and co-op Continue for `5_8`.
4. [LevelExistsOnCurrentDisc](../../src/game/moh_ld.cpp) checks for
   `data/%d/%d_%d/comp.viv`. Neither `DATA/1/1_10/` nor `DATA/5/5_10/`
   exists in either filesystem. Every stage in the two chains has a
   corresponding `comp.viv` on at least one disc. Changing a button or
   forcing the stage number would still leave the loader without its data.

## What the text preserves

In `DATA/LOCALIZE/Global.viv`, open `Global@ENGLISH@shell.loc` at member
offset `0x84760`. Match each `[LABEL]` to its own `[ENGLISH]` value.
`MISSION9_TEXT` names *Supercarrier Sabotage*, while `MISSION10_TEXT`,
`MISSION10_TEXT_CAPS` and `RESCUE_AT_DAWN` name *Rescue at Dawn*.
The numbered labels are consecutive **by ID**. The file sorts them as
strings, so the block for 10 appears before 9.

### Objective and location prompts

Pair the lines of `Global@prompts.als` with `Global@ENGLISH@prompts.off`
and `Global@ENGLISH@prompts.str`. The English OFF begins with a little-endian
16-bit count followed by that many 16-bit **lengths**, including each NUL.
Read STR sequentially. The 1,147 lengths consume all 36,255 bytes.
`LandmarkStamp1_10` (235) says Philippines. `TimeStamp1_10` (247) is empty,
so the title alone gives no specific date or mission start time.

| Rows | Identifier after `1_10Objective` | Evidence |
| --- | --- | --- |
| 952–953 | `InfiltrateCamp`, `OpenMainGate` | Camp entry and gate |
| 954–957 | `RescuePOW0`, `RescuePOW1`, `RescuePOW2`, `RescuePOW3` | One general prompt and a counter through 3 of 3 |
| 958–959 | `RescueBrother`, `EliminateCommanderShima` | Joe's brother and Shima |
| 960–961 | `DestroyPlane`, `GetOutOfPlane` | Two aircraft prompts |
| 962 | `RescuedEdwinRose` | A named rescue message |

These are eleven **strings**. The missing scripts would be needed to tell
which messages were objectives, which were optional, or in what order they
would appear. No objective here establishes a medal condition.

### Dialogue and proposed ending

Both discs contain both tables. For mode `N`, open `DATA/LOCALIZE/N.viv`
and pair `N@N_10.als` with `N@ENGLISH@N_10.off` and `N@ENGLISH@N_10.str`.

| Mode | ALS offset | OFF offset | STR offset | English STR bytes |
| --- | --- | --- | --- | ---: |
| 1 | `0x20d0` | `0x191fc` | `0x19270` | 5,290 |
| 5 | `0x2050` | `0x1df80` | `0x1dff4` | 5,284 |

The two 1,603-byte alias lists are identical. Each 114-byte OFF describes
**56 rows with 54 distinct IDs**. Rows 23–24 and 45–46 repeat. A dictionary
keyed by alias would lose two rows. Comparing by position gives **55 identical
English rows**. At row 37, `Prisoner2_YouLookLikeAGuy_3090`, the co-op
version drops “kinda” and the following space. Each mode has 13 language
tables. Some contain placeholders or empty strings, so their presence does
not establish 13 completed translations or any recorded voice tracks.

| Rows | How to find the evidence | What the surviving dialogue describes |
| --- | --- | --- |
| 0–4 | `Floyd_WelcomeToLuzon_3038` through `Floyd_WeveTracedShima_3044` | Floyd briefs Griffin in Luzon. An earlier escape from Palawan is background. Griffin and Bromley should approach through a cemetery to the west, disable the alarm and open the main gate for the Rangers. |
| 20–25 | `Bromley_DisableAlarmsFindBrother_3079` at 25 | The line itself sends Griffin to the sweatboxes while Bromley handles the gate. The alias mentions alarms. The explicit alarm instruction is in row 3. |
| 40–44 | `Shima_PutHimInCar_3095` at 41 | A car, pursuit and a truck. Compare the animation paths below. |
| 47–50 | `Griffin_CutMyRopes_3105`, `Griffin_GotPlaceWired_3111` | A bound prisoner, a plane carrying gold, Shima's trap and a vault wired for demolition. |
| 51–55 | `Floyd_YouWantALift_3115` at 52 and `Griffin_ShimasDead_3119` at 55 | Floyd refers to Cabanatuan and a promotion. The last line addresses Joe, treats Shima as dead and leaves the gold unresolved. |

This supports a planned reunion and a different ending. Row order is a
localization index. It cannot recover scene order, branching, the outcome
of every objective, or an actual playable finale.

## Loading screen and movie files

Both discs contain `DATA/LOADING/1/load1_10.gsh` and
`DATA/LOADING/5/load5_10.gsh`. Each file is 287,360 bytes. They differ at
just one byte, `0x46278`, the mode digit in the trailing name. The art is
identical. A local decode shows the title above a night approach to a camp.

For these two SHPG files, read the big-endian width and height at `0x34`
(640 × 448). The CI8 indices start at `0x40` in 8 × 4 tiles, 80 tiles per row.
Read 256 big-endian RGB5A3 entries at `0x46060`. All have the opaque bit
set. Expand each five-bit channel with `(v << 3) | (v >> 2)` and set alpha
to 255. SHA-256 of the resulting top-to-bottom RGBA bytes, excluding any
PNG header or compression, is
`21a5ec4c81daf3677570db73f3d6fb42d6b0e63bab12ce7d2c55d898c5894072`.

The matching `DATA/LOCALIZE/INTRO/1_10` and `OUTRO/1_10` file pairs are
misleading on their own. The 544-byte LOC files are identical, with only
spaces or NULs in all 13 language blocks. The identical 175-byte STF files
contain timing and layout fields. Neither disc lists a corresponding
`Lv_10in.mad` or `Lv_10out.mad`. The VIV tables supply the story text.
These placeholders provide no evidence of a finished movie.

## Where the animation names survive

Read each `level.viv` and search its ASO members for NUL-terminated paths
beginning `Gags/level_10/`. Deduplicate the **full path** across both discs.
There are 84 occurrences of **17 distinct animation paths**. Seven archives
contain an ASO with the same Mission 10 filename, and several other ASOs
reference some of the same paths. Counting files or occurrences overstates
the result.

| Stage folders under `DATA` | ASO member | IDs in the paths, with the initial `M` omitted |
| --- | --- | --- |
| `5_1`–`5_5`, `5_7`, `5_8` | `M10L_012.aso` | 101201–101208. Donny, Shima and a soldier around a car. |
| `1_5`, `5_5` | `m05l_008.aso` | 101902 and 102001. A bodyguard and Donny. |
| `1_5`, `5_5` | `m05l_011.aso` | 101209–101212. Shima driving and crash poses. |
| `1_5`, `5_5` | `m05l_013.aso` | 101203 again. |
| `1_7`, `5_7` | `m07l_023.aso` | 100301. Shoveling. |
| `1_7` | `m07l_027.aso` | 100402. Yelling. |
| `5_8` | `m08l_009.aso` | 100402 again and 100403. |

For example, in Disc 1 `DATA/5/5_5/level.viv`, the 2,280-byte
`M10L_012.aso` contains these two names under
`Gags/level_10/M10L_012/Animations/`:

- `M101201_Donny_march_tiedHands`
- `M101202_Donny_intocar_tiedHands`

The same ASO also references a Mission 4 jeep animation. This is why the
check selects paths inside the records. A matching path establishes a
reference. Whether all seventeen clips have intact, independently playable
keyframes or run in the levels that contain them is unverified.

### What other missions reused

The strongest mechanical evidence is in both versions of stage 7, *In Search
of Yamashita's Gold*. Open Disc 2 `DATA/1/1_7/level.viv` or
`DATA/5/5_7/level.viv`. In the respective `1_7_P.bpd` and `5_7_P.bpd`,
find `JPAQ_IMech_AnimatedSuperDestructMech_Truck` (class
`AnimatedSuperDestructMech`). Resolve the little-endian string indices
from the start of the object record.

| Field | Resolved path or suffix |
| --- | --- |
| `+0x40` | `1_07_JapaneseTruck.crp` |
| `+0xc0` | `Mechanics\1\10\M109005_Truck_Explode_Left.mvd` |
| `+0xc8` | `Mechanics\1\10\M109006_Truck_Explode_Right.mvd` |

The two corresponding 6,416-byte motion files are in each stage's
`mvd.viv`. Each matches its counterpart across modes. The packaged
`1_07_JapaneseTruck.msh` and the object's CRP reference carry Mission 7
names. This is direct evidence of a Mission 7 object referencing
Mission 10 motion data. It leaves the model's original provenance open.

Both stage 7 BPDs also name `1_10_seaplane_holodeck_door.crp` at
`A_P_mech_teleporter` + `0x40`. The same 80-byte
`1_10_seaplaneHolodeckattatch.mvd` (spelling on disc) appears in the
`mvd.viv` archives for stages 5 and 7 in both modes. The stage 5 player
attachment objects instead refer to a `1_09` door. The filename alone
cannot identify a seaplane mesh or reconstruct a route through the camp.

### Limits of the environment search

Across **95 VIVs and 18,307 directory entries** (copies counted separately),
the [environment check](../../tests/test_rescue_at_dawn.py) examines 8,852
members. It searches the ASCII names and stored bytes, case-insensitively,
of 1,607 MSH, 2,155 GSH, 460 CPT, 460 CDB, 432 RTC, 2,572 CSF, 1,082 O
and 84 COL members. The explicit markers are `1_10_`, `5_10_`, `M10L_`,
`level_10/`, `Cabanatuan`, `Rescue_at_Dawn`, `Luzon`, `seaplane`,
`holodeck` and `sweatbox`.

No marker matched in that set. This search excludes the loose loading
screens, localization, ASOs, MVDs and BPDs described above. It would miss
renamed, compressed, hashed or unnamed assets. Without a known Mission 10
environment to compare, we cannot attribute a surviving terrain mesh or
texture to the camp or rule out visual reuse.

## What the alarm code can tell us

The briefing led to a separate check of the shipped alarm system. The
[registry](../../src/script/alarm_registry.cpp),
[nearest-alarm queries](../../src/script/alarm_queries.cpp),
[occupancy](../../src/script/alarm_occupy.cpp) and
[activation flag](../../src/script/is_alarm_activated.cpp) survive.
See the [engine notes](../Script.md#alarm-registry) and
[isolated PowerPC tests](../../tests/test_alarms_and_messages.py).
The shared prompts include `TurnOffPrompt` and `TurnOnPrompt`. The
19 level archives with `NPC.cbs` also carry `Alarm.aso`, which references
`M032202_Jsoldier_pulling_alarm_switch`.

To check usage, resolve the seven alarm targets from the 583 big-endian
CRC/address pairs in `g_BIFCRCArray` at `0x802c3528`. Compare CRC and
index with the 16-byte little-endian entries after the 20-byte header of
each level's `bsbifunc.dat`. The [GameCube opcode notes](ps2/script-opcodes.md)
explain the table. Look for aligned little-endian words
`(slot << 16) | 0x1a` in each CBS code block. The count at byte 100
precedes a sequence of word counts and word arrays. The test checks the
trailer to avoid silently skipping later blocks.

| Slots | Operation | Matches per `NPC.cbs` |
| --- | --- | ---: |
| 409, 410 | Register, unregister | 0, 0 |
| 411, 412 | Find closest, check availability | 3, 1 |
| 413 | Claim or release | 6 |
| 414, 415 | Read activation, set activation | 5, 0 |

The scan covered **2,238 CBS files and 2,543 blocks**. Every hit was in
one of the 19 NPC copies. No scanned word matched registration, removal
or setting the alarm flag. Word matches can include operands and do not
prove a branch ran. Native calls or other activation paths remain possible.

We also checked object names and classes across 24,315 BPD placements
in 28 level archives. The only names containing `alarm` are two
`SoundDefTrigger` objects in both `1_1` and `5_1`. Their approximate
positions are (0.78, −5.12, 0.55) and (−33.17, 1.85, 1.07).
They are sound triggers. Neither their names nor a switch animation
establishes a usable AI alarm or a location in the missing camp.

## Independent checks and remaining questions

- The two VIV directory forms are `c0 fb` (count at byte 4, entries at
  byte 6, 24-bit offset and size) and `BIGF` (count at byte 8, entries at
  byte 16, 32-bit offset and size). Directory integers are big-endian
  and each entry ends with a NUL-terminated ASCII name.
- The [BPD layout notes](ps2/bpd-format.md) provide background. The test
  checks GameCube version 13, walks records starting at the offset at byte
  72, reads the count at 76 and resolves indices via the string table at
  84. It checks that the records end at the class table.
- The following SHA-256 values are for the indicated files or member
  **as stored**. They allow comparison without sharing assets.

| File | SHA-256 |
| --- | --- |
| `DATA/LOCALIZE/Global.viv` | `3631d0b0de265b8de140324f9f320621fd0e3762d62809ca03bfc913b412b282` |
| `DATA/LOCALIZE/1.viv` | `311084d630edd802406ece5c4f9a38ae1084241331b1d5879f09eccc397d4903` |
| `DATA/LOCALIZE/5.viv` | `76720826e2295e840b1fc348dd6f2702dd28edfc3157e2b64138743f97970155` |
| `DATA/LOADING/1/load1_10.gsh` | `499bafed2ab3ffecf5c790d9651ebc7aafe870b2b947364449b15f056ddab51a` |
| `DATA/LOADING/5/load5_10.gsh` | `00db34064b5f05ca37dabc802da5ce3479814b9c8e5c9c1424f5ed8a984d9ed8` |
| `M10L_012.aso` in Disc 1 `DATA/5/5_5/level.viv` | `cf27ad03c3d2f8e9f722852e142ac812de513e5b09d3713c203f714537271368` |

The next useful comparison would be the same paths in other retail
versions or a documented prerelease build. A stage archive, placement
table or script would let us test more than names. The remaining material
cannot establish a playable map, a complete soundtrack or voice bank,
how far development progressed, or why EA dropped the mission.

This Codex-assisted investigation concerns retail data and existing
matching code. It changes no build inputs or progress credit.
