# Sacred Gold Plus 1.3.7 candidate checks

The [game manifest](../../distribution/game-1.3.7.json) has SHA-256
`8b949e4a194a94e9a917e381e3a665210deee7ee5a708a0ce28b91ff8bcc54a0`.
Each [1.3.6 input](../../distribution/game-1.3.6.json) passed its size and
SHA-256 checks before the build. A second build in verification mode
matched all five images and both copies of the manifest.

| Game | Bytes | SHA-256 |
| --- | ---: | --- |
| EN | 152786844 | `b06763ad25fa980a1a75e281b80015e6c89485cef60f910806390ad19895d9ef` |
| IT | 159029760 | `a782729f11d223c159bf025315ea15f4a3d868b5c9dd86f2cf14315ae7f18922` |
| FR | 162560728 | `8ff4fda7c0098aec2a9c9a257afb0d959f907cfa833f8e2ea59ea228c63419a5` |
| ES | 162490072 | `3479c13fca288a98ce53b50ba6ffd6710bff7c84d1eb9aa6be28a29120f5fd87` |
| DE | 162932492 | `6cc4943ece34b2742e0fe37664f7442ba01a5bdcedfdd8f7de81381649a9afe5` |

## Route 47

On a French 1.3.6 test save prepared inside the cliff cave with the
first encounter pending, the player walked out and onto the tile
immediately below Mira. The two Grunts blocked the path. Talking to
Mira produced the message about more Team Rocket members ahead.
Leaving through the cave and returning produced the same result.
The initial TM-only 1.3.7 build (manifest SHA-256
`1d5a529780f2ac2365871b0a09cb0e158dace7132d4fc625b1eec603e8e58ab7`)
failed at the same step. The 12 matching checkpoints yielded identical
images. Neither run needed a battle or an earlier defeat to trigger
the problem.

The coordinate event on map 151 checks X 141, Z 397 and variable
`0x61A0` equal to zero. Export 7 in script member 260 then reads the
player's height. The walkable plane gives the player object a Y of
20. Command 685 divides that value by two. The old script compared
the result against zero and ended immediately. Direct interaction
uses export 8, which can display message 16 even before a victory.

Changing just that comparison to 10 on a disposable copy allowed
the same input to start the Multi Battle. The first scripted attempt
to advance the dialogue had a malformed button command. The corrected
replay started at cold boot. Two additional tests with the encounter
pending but the Grunts already hidden still started a battle with no
opponents visible on the bridge. That single-byte proposal was discarded.

The second trial checked the Grunts' shared flag `0x3FE6` after the
height check and before any sound, lock or movement. Alakazam's two
interaction paths had identical 19-byte endings. Both now share the
same ending, preserving the conditional turn toward the player. The
new test fits inside the unused duplicate. The script keeps its length,
export table, movement data, battle, healing, defeat and victory paths.
Four operand and instruction ranges differ in 14 bytes from 1.3.6.
The map, coordinate event and save format are unchanged.

For an open encounter the bytecode test enumerates all 65,536 height
values with both possible Grunt visibility states. Only height 10 with
the Grunts present reaches the original battle entry. This covers the
script predicate. Closed encounters are filtered earlier by the map.
Alakazam's cry command and message ran on both sides of the flag check
in the second trial. The tests did not evaluate audio quality.

A closed encounter with visible Grunts can give the same dialogue and
obstruction on an artificially inconsistent save. No normal victory
was shown to create this state. Changing the bridge check cannot
repair it. A separate artificial case with Mira hidden and both Grunts
present started the encounter despite her missing field sprite.
The patch preserves story data. The original reporter's save, emulator
and exact version were unavailable for comparison.

### Playing through the encounter

The French candidate matched the second trial byte for byte. After
the missed trigger on 1.3.6 the player made an in-game save directly
below Mira. Continuing on 1.3.7 preserved the party, Bag, three occupied
extension slots and Plus settings in memory. Standing still did not
start a battle. One step to the right and one to the left triggered
Mira's invitation. Three turns of Surf won the battle. Both Grunts
left, the player could move west, and the encounter stayed cleared
after walking back through the cave. A native save advanced from
generation 116 to 117. Cold Continue preserved the victory and the next
encounter with Buck started at (125, 389).

For a separate defeat test a copy of the pre-battle save had the party
reduced to 1 HP and a nearby respawn requested. The game returned the
player to the Pokémon Center in Ecruteak instead. The team recovered,
the encounter stayed pending, and the player flew to Cianwood and
walked through the cave to the bridge. All four characters were
present and the Multi Battle opened again in the same process, without
reloading or editing the party during play. These are melonDS tests
on prepared copies. They cover this section of the route.

## Reusable TMs

The [recipe](../../sgp131/release_137.py) admits nine disjoint edits.
Four cover the title, Continue screen, Plus settings version and settings
checksum. Four repair the Route 47 script. The TM edit changes
the branch at 0x020825A6 so the
party menu skips the call that consumes the TM. The builder checks the
whole teaching routine, the adjacent literal, the menu descriptors and
every byte outside the allowed edits. Save layouts and item IDs stay
unchanged.

The ARM tests ran with the five original 1.3.6 images and their isolated
TM changes. They use synthetic party data and simulate text and heap
services. On the full English candidate, melonDS in interpreter mode
started with a copy of an earlier save prepared with one TM01 and two
free move slots. Blastoise and Raichu each learned Focus Punch. The Bag
showed one TM01 after each use. After an in-game save and a cold Continue,
both still knew move 264 and the Bag still held one TM01. The save
advanced from generation 113 to 114. The extended Bag and existing Plus
settings survived. An earlier experimental fixture with inconsistent
box checksums failed a save even on 1.3.6. It is excluded from this result.

## Bedroom mailbox

A player reported a purple and white flash followed by a freeze on
leaving the bedroom on DSi with TWiLight Menu++ 27.25.1 and
nds-bootstrap 2.17.0, using the default settings without cheats.
The [console test procedure](../native-hardware-validation.md#bedroom-pc-comparison)
records the flash and the loss of movement separately.

The English 1.3.6 patch from the published ZIP applied to HeartGold USA
(Rev. 0) produced the same target with xdelta3 3.1.0 and Rom Patcher JS
at `3183884086825c3a57c72026234debcef1e2240c`. Both matched SHA-256
`244e574ab26055912f020af8201e28ff3f9dc10085a9e8e0e5b5b4a8d575612d`.

Each run used a new melonDS process on macOS, the interpreter, software
rendering, a fresh empty save and no cheats. The player chose the girl
and walked to the PC. In A, she went straight to the stairs. In B, she
opened the mailbox, saw Ethan’s letter, closed it with B without reading
it, then followed the same route. The first two games ran twice per
route with the same times. The new build ran once per route. The
interval ends on the first frame with the expected downstairs position.
All ten runs continued through the conversation with Mom and a walk
downstairs.

| Game | A, frames | B, frames |
| --- | ---: | ---: |
| HeartGold USA Rev. 0 | 59 | 59 |
| Plus 1.3.6 EN | 58 | 58 |
| Plus 1.3.7 EN | 58 | 58 |

No flash appeared in the sampled images. The 1.3.7 run captured 310
consecutive frames. The same 310 frames in the 1.3.6 repeat matched
pixel for pixel. The player sprite faded back in without a reversal
in any RGB channel. The Mac tests use direct boot. They do not exercise
TWiLight Menu++ or nds-bootstrap. The DSi report remains unresolved.
There is no PC or map transition fix in this candidate.

Thirteen more cold boots checked whether “Lyra” could refer to the
sender. With the boy selected, the mailbox lists Lyra. For each of the
three games we tested a direct exit, closing the mailbox without
reading, and opening Lyra's letter before closing the mailbox. We also
opened Ethan's letter as the girl in each game. A separate 1.3.6 run
cancelled at the Read prompt. We confirmed the open letter on screen
in all six reading tests. All 13 runs reached the downstairs walk with
the same stair times as above. The 310 frames at mailbox exit matched
between the two Plus versions for each of the three additional paired
mailbox sequences. The experiment did not identify which interaction
the player used on DSi.

## New games and existing saves

Each language reached the downstairs conversation and accepted
movement after it on a fresh boot. The title, initial Plus setup and
Plus settings screens displayed V1.3.7 in all five languages. The
initial setup appears on saves without existing Plus settings. The
ordinary Continue screen on an already configured save skips it.
Options and Guide were reopened after a cold restart. The two
published Guide views matched their 1.3.6 counterparts. Only the
last version digit changed in the two published Options views.

Twelve raw-save runs used ten distinct starting images. Each ran
Continue, a native save, full process exit, cold Continue and menu
checks. All 300 checks passed, including the native bank and generation,
party, boxes, Day Care, story state, Pokédex, normal and expanded Bag
slots, and existing Plus settings. Inputs and original fixtures
remained unchanged. Coverage included older unconfigured saves,
configured English and Italian playthroughs with populated extensions,
an archived Italian save, and French, Spanish and German examples.
Two cases started from the exact English and Italian outputs of
1.3.6 saves regenerated from earlier copies. The tests used no emulator
savestates. They cover the sampled progress and inventories only.

## Optional codes

The five XML and MCH pairs each contain six general options and 25
wild Pokémon natures. The desktop MCH reader and the Android XML
parser on a JVM read back the same entries and notes with all codes
off. Each localized README identifies its game by the full SHA-256.
These checks do not exercise an Android installation or RetroArch.

On the Italian candidate in melonDS, a level 47 Camerupt kept the
selected Adamant nature through capture, saving and a cold restart.
At the Pokémon Center, the interval from confirming treatment to the
first step took 856 DS refreshes with codes off and 376 with fast text
and healing together. This measurement includes the scripted input
delays. The optional transition code started the black screen earlier.
The first voluntary step still occurred at refresh 221, and holding
Down through the door could move the player one extra tile. The new
lists warn about this behavior. The game has no global speed change.

A separate experiment that skipped waits failed both single-input
door trials and duplicated or missed steps in other scenes. Those
trials account for the timing sweep's incomplete status. That experiment
is excluded from the game and from both code lists.

## Regression checks

The local Python 3.14.7 test runner completed all 177 Class A suites
and 76 Class B suites. The two classes executed 4,053 and 179 test
methods respectively. There were 605 and 726 skip events, including
checks that require older private inputs. Some methods contain multiple
subtests. The 5,349 collected tests include skipped cases.

On Italian 1.3.6 and 1.3.7, the same raw save, melonDS executable and
input sequence gave the following first accepted inputs in frames.
Each test also verified rejection one frame earlier.

| Menu | First command | First reopening |
| --- | ---: | ---: |
| Options | 76 | 66 |
| Guide | 84 | 66 |
| Bag | 79 | 93 |
| Party | 70 | 89 |
| Pokédex | 69 | 92 |
| Pokégear | 72 | 87 |

The candidate passed the cursor, touch, brightness and scrolling
checks. Field measurements matched 1.3.6 on Route 34, north of
Goldenrod, at the Blackthorn City Poké Mart exit, and during sustained
walking and cycling. The city comparison covered 37 locations with
166 movement segments, 18 boundary crossings, two gates and 18
continuous approaches. The movement, object and timing results matched
the previous build throughout this sample.

## Package and patch checks

The local [package contract](../../distribution/release-1.3.7.json)
has SHA-256
`203566aa161325e11ad8c4873fd1cccf7f40c30a4286773c445d6a94ca60ac9e`.
The [delivery receipt](../../distribution/build-input-delivery.json)
identifies `Sacred-Gold-Plus-1.3.7.zip`, 1,186,835,634 bytes, SHA-256
`daaa6382ebafce9f2358aeed61f60fba61da621cd426a2014637d92c36837bd5`.

The packer checked 280 routes with xdelta3 and Rom Patcher JS.
There were 31 complete inputs, including the USA backup, for 155
routes. For 25 older Plus builds, the remaining 125 routes used
the authenticated 1.3.6 archive and two projections per source.
Those projections exercise all bytes the delta reads. They do not
constitute a test with 25 additional full game images.

The archive reopened with 366 distinct entries. Its checksums, 18
PDFs (286 pages), 15 optional code files and five updater manifests
matched the staged files and identities. Each language had a primary
patch and 55 direct upgrades. Both decoders reapplied the five primary
patches to the same HeartGold USA (Rev. 0) backup and the Italian
updater to Italian 1.3.6. All six outputs matched the target hashes.

The French primary patch had SHA-256
`130aab95dbef007747f4f21dc0612cdea554dba301c6d56e6a58ae4128c00c79`.
After applying it to the USA backup with xdelta3, a cold boot from the
same cave save reached the Multi Battle menu. All six checkpoints from
the cave exit through that menu matched the successful test build.

### Italian upgrade from 1.3.6

We rebuilt both Italian patches and compared them byte for byte with the
ZIP. The 15,260,170-byte US primary patch and the 684-byte Italian updater
produced the 159,029,760-byte Italian target listed above. Both xdelta3
and Rom Patcher JS reproduced its SHA-256. The updater requires the
Italian 1.3.6 input with SHA-256
`658ec6c1ce8e981e1d68b9ba8a06cf8da929b7ff6572af1e83988419701fb3f2`.
The updater itself has SHA-256
`207d8ac985c04fb1b0fafd41ce56c764abf356630de41cb7ea18720778023969`.

A fresh game on a byte-identical copy of the updater output reached
the downstairs conversation and accepted movement. Two local melonDS
executables then loaded the file decoded from the packaged updater.
Each started with an independent copy of the same additional Italian
save, used the in-game SAVE command, exited and reopened the game in
a new process. Both passed all 25 save checks, including preservation
of three occupied extended Bag slots. The two runs produced identical
raw saves and all 24 corresponding screen captures matched. This adds
one distinct save to the original matrix. It tests the update on macOS
and leaves installation and on-device behavior unverified.

### Recovery

The new ZIP supplied all four developer inputs. Its recovery deltas
and the USA backup restored all five 1.3.6 games byte for byte. After
updating the local delivery receipt, the documented command line
restored those same games separately from each ZIP. Verification using
the inputs recovered from 1.3.7 reproduced all five candidate images.

## Coverage limits

No physical DSi or 3DS result is available for this build. These checks
do not establish full playthrough or hardware compatibility.
