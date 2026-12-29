# Sacred Gold Plus 1.3.7 candidate checks

## Current build with Walk speed and selectable rules

Two builds from the five authenticated [1.3.6 images](../../distribution/game-1.3.6.json)
produced identical bytes in every language. Each output has the same
size as its 1.3.6 input. The [game manifest](../../distribution/game-1.3.7.json)
has SHA-256 `110b9067e6f3265112c98e90cf18c479816b913b0bb9a7bc4ae63f86a55cda1a`.

| Game | Bytes | SHA-256 |
| --- | ---: | --- |
| EN | 152786844 | `9890197e4261c40c15950ff82b3b16f2a26147b4d33bdea8b6dcbea3dd03f580` |
| IT | 159029760 | `c4514e166b692e5b2274ec9d16ae14c0bb4ffb4750feaf64d5f4d5c635664ac3` |
| FR | 162560728 | `d0760b7bad13daf478dd06f0f38fe42e534b15202652389980fd0a1436cbf17a` |
| ES | 162490072 | `43a08483e16486d56cb1a048108d7911fd5b407ed07fb4f39fdffd2270d9b320` |
| DE | 162932492 | `a5980692407a8d4ba4497e3fbf73c857df4073f425b014d008a8dce9cd97f4b6` |

### Changes from the earlier selectable build

The binary comparison allowed only the settings scene, its directory,
module and callbacks, the [walking code and labels](../../sgp131/README.md#walk-speed-in-137)
and the two field edits. All other bytes matched in each language.
The original Shiny search routine reproduced all 1,850 bytes. Overlay 54
fit with 392 bytes left in memory and 16 bytes left in the original file.
Both decoders recovered the exact 65,144-byte scene. Each edition passed
35,604 render plans for the three speeds and the rule panels.

### Movement on the Italian game

The first pair used a dedicated early-game save in melonDS on macOS.
Both runs began with a normal 16-refresh step. Holding R in Hold R mode
reduced the steady step interval to eight refreshes. From X 695, Z 399
the same input ended at X 690 in Normal and X 687 with R. The later
leg without R ended at X 690 in both modes. The two short turns stayed
on the same tile.

The avatar's running status affects encounter checks, sounds and nearby
characters. The original command must reach the avatar even when a
faster command goes to the object and follower. In the 30 main runs
(ten scenarios at three settings) 103 walking steps and 378 running
steps used the faster animation. Running with B and running with
the touchscreen toggle both went from eight to four refreshes per
tile at full speed. In 390 accelerated steps with a follower, the
follower started toward the previous tile two refreshes later.
These traces check command selection and movement. They do not
measure encounter probability.

The full field comparison used 50 starts. Twelve more starts filled
gaps in the short input tests and checked release on either side of
an input poll. The additional taps of 3, 5, 7, 9 and 11 refreshes
ended on the same tile in all three modes. Releasing the direction
and R at refresh 5939 yielded two steps. Releasing at 5940 yielded
three in both Normal and Hold R because the game sampled the release
at 5941. No fourth step followed. Long holds can cover more tiles
before a turn. In the running comparison, 152 direction segments gave
291 completed steps in Normal and 303 in each faster mode.

Exiting the Pokémon Center, a roaming character blocked different
tiles on two runs. Opening Options and applying Normal reproduced
the same obstruction as Hold R without pressing R. The game used
the occupied tile for the collision in each run.

Six paired ledge runs checked walking, running and an accelerated
approach. On Route 45 the second step sped up before the ledge. The
jump and the first step after landing kept their normal commands.
In Blackthorn City, accelerated walking and running resumed after
the follower completed both parts of the jump.

Walk speed affects movement on foot. It leaves the game clock and
audio speed alone. The patch includes no frame interpolation,
global fast-forward or widescreen renderer.

### Walk speed, rules and saves

We ran the same five cases in each language. Each run used a separate
copy of an older save, saved through the game and reopened that file
in a fresh process. The starting profile was empty except in the
last case.

| Action in Options | In the current session | After a cold restart |
| --- | --- | --- |
| Discard Fast and custom rules | Normal, original rules | Normal, original rules |
| Apply Hold R and custom rules | Hold R, custom rules | Normal, custom rules |
| Apply Fast alone | Fast, original rules | Normal, original rules |
| Apply custom rules alone | Normal, custom rules | Normal, custom rules |
| Change speed with an unknown profile | Hold R, rules read-only | Normal, original bytes retained |

The custom profile in this test was `3256477E`. The unknown value
`FFFFFFFF` was set only on disposable copies. A separate set of
12 save tests on ten inputs passed 300 checks across the five
languages. Five new games reached the first floor and accepted a
movement command. The first Options page showed 1/15 in every language.

On the French game we also entered the Route 47 event with Hold R.
With the Grunts present, Mira spoke and the double battle started.
In a prepared state with the Grunts hidden the player passed through
to the next event. Four distant actors initially had a different
height while the terrain loaded. All actor records matched the
earlier build at the event tile. The prepared state does not establish
which route a player took before reporting the problem.

### Regression tests on the compiled games

The full repository run executed 4,280 test methods across 253
groups. All groups passed. The runner also recorded 1,331 skip
events, including checks that need older private builds. The skip
count in each group matched the previous selectable build. All 63
checks in the 1.3.7 group and all six TM teaching checks ran.

With Walk speed set to Normal, the Italian game matched the 1.3.6
reference on five field routes and 166 segments in 37 locations.
We also compared 18 map transitions, two gates and 18 walks across
map boundaries. The recorded results matched the previous selectable
build after accounting for the new ROM hash.

We replayed all 52 rules scenarios from the previous selectable build
with the same inputs, including 30 cold restarts in 86 processes.
Of 662 screenshots, 621 matched exactly. Only the last digit of the
Options counter changed in the remaining 41. We checked all four
counter changes, from totals of 14 to 15. Commands, game outcomes
and saved values matched the reference.

On the Italian game, timings matched the previous selectable build
for all six menus. Options took 75 DS refreshes to accept the first
command, one after becoming visible. Reopening took 65 refreshes.
The black interval lasted 56. Four input phases also gave the same
repeat timings. These are emulated refresh counts. End-to-end input
latency on a physical display remains unmeasured.

We tested Shiny Search on Route 45 with a dedicated save copy. At
zero charge the game declined the request. With Hold R selected it
counted tiles toward the required 40 steps. Applying Fast and a
charged search together queued one request, spent the 40 points
and started a battle with Camerupt. After the knockout, SAVE and
a cold restart, Pro mode, the target, a chain of one and the search
generator state persisted. Walk speed returned to Normal.

Each language had 31 optional codes with 58 conditions and 165
write locations checked against the game. The Italian capture test
selected Adamant and retained the Pokémon across a cold restart.
When replaying the six older codes individually, one measurement
changed. During fast healing the lower screen changed 24 times
instead of 26. A repeat showed a one-refresh black patch of 24
pixels beside the Guide button in the **previous** game. Those
pixels stayed green in this build. Healing and movement timings
matched the previous game.

The complete historical comparison still differs at ten of 519
entries. These third-party codes share addresses with the Options
overlay. Their conditions did not match the overlay in the samples
we checked with codes disabled. This does not establish that running
those codes during overlay changes is safe.

### Route 47 and bedroom checks

The French replay covered the double battle, winning, leaving through
the cave, returning, saving, restarting and reaching the next event.
After losing, the player could retry. We repeated the win because
four position samples differed by one polling interval (three DS
refreshes) from the earlier selectable build. Both runs matched the
first 1.3.7 build at all 44 movement samples, on all 34 images and in
the save. Four images differed from the earlier selectable build at
the water's edge. The event outcome and the route were unchanged.

On cold English starts with cheats disabled, the direct exit and
the exit after using the bedroom PC both took 58 refreshes from
the map change to the first downstairs position. All 310 screen
pairs around PC closure matched the reference. The player could
move after the downstairs conversation. We did not reproduce the
reported flash or freeze in melonDS. The DSi report concerns 1.3.6
with TWiLight Menu++ 27.25.1 and nds-bootstrap 2.17.0. The installed
language and game hash remain unknown. Testing on a physical DSi,
3DS and Android handheld is still pending.

### Package replay

The candidate ZIP has 366 entries, 1,204,597,556 bytes and SHA-256
`51197027a7adc9e72be2629cce5c607c2ee6cae61588598ae7b4f0c0bc6b1daf`.
The checks covered 56 input routes per language, 280 in total,
18 PDFs with 290 pages and all five optional code sets. The English
preview matched the ten final English PDFs byte for byte.

We separately extracted the five primary patches and applied each
to the unmodified US revision 0 game, SHA-256
`65f02a56842b75aa92d775d56d657a56fe3fa993550b04dc20704ab82d760105`.
We also applied the Italian updater to the exact Italian 1.3.6
game. Both xdelta3 3.1.0 and Rom Patcher JS at
`3183884086825c3a57c72026234debcef1e2240c` reproduced every output
byte for byte. The replay included fresh French and Italian games
and a Continue, SAVE and cold restart on a separate older Italian
save copy with two melonDS builds. Both passed all 25 checks.

## Previous build with selectable rules

The following measurements and hashes through the optional codes section
describe the build before Walk speed. Use the current table above to verify
the newer game.

Two builds from the five authenticated [1.3.6 images](../../distribution/game-1.3.6.json)
produced identical bytes in every language. Each output has the same
size as its 1.3.6 input. Its original manifest
had SHA-256 `83de4f55423fe522d5d7e3e7f9679d417710428d44248db6dd4e84afa095b5fc`.

| Game | Bytes | SHA-256 |
| --- | ---: | --- |
| EN | 152786844 | `1a6d8b2db926c8b546bc4b1b3f8d3ddc273edd541f0ce1f8c2097637901b3609` |
| IT | 159029760 | `25c89cd2aaf838d3fb6de177bb82bfb15e57e3530c35c69c6a56bae1eacf89ec` |
| FR | 162560728 | `1f322c5fcbf5da2372d5610f37b070e8e9520e1c3db36f7ee40551c6b5d9ad2a` |
| ES | 162490072 | `27831e39ccd5e70def5d273eb5c69732b535c573f1877a5466ceeb103a01c965` |
| DE | 162932492 | `a02d17cfeb9f129d8b1c3002a3a1e614771e5743b306b863f0439278fd8a869f` |

### Save data and rule selection

The rules use two adjacent variables in the general save block,
`0x415C` and `0x415D`. The 36-byte Plus event record (HF02)
starts immediately after the pair at offset 0x2BC. Native flags still
start at offset 0x2E0 in the same array.
The script audit included direct accesses and both indexed commands.
In these five games neither command reaches the pair. The layout,
bank selection and checksums remain native.

A zero word selects the 1.3.6 defaults. The other 127 valid values
range from `0x32564701` to `0x3256477F`. The TM and HM setting is
independent of the EV and IV preset. Switching back to Default keeps
the custom stat choices for later. The panels reject other nonzero
values and preserve the original word. An unrelated tool that wrote
an exact valid value would be indistinguishable from the game.

### Teaching moves

The ARM tests loaded the installed routines from all five outputs.
They ran with simulated party records and text and heap services.
They exercised the 92 TMs and eight HMs, quantities 1, 2, 98 and 99,
a quantity lookup for a missing item, a sparse pocket with its last slot occupied and the
neighboring pockets. With two TM01s, successful lessons in Custom,
Original and Custom left two, one and one respectively. Switching
modes cannot recover a TM that was already used up.

### Playing with both settings

We ran 52 scenarios in 86 melonDS processes on macOS, with 30 cold
restarts. The tests used copies of saves. Several put the player
directly into a specific situation. These are targeted checks. We did not play through
the whole story. We compared the commands,
observations and 662 screenshots to the preceding build with selectable
rules, before the menu timing change. All matched. Four rejection tests
used an updated test driver with the same input sequences.

* All five languages reached the new rules after Professor Oak's
  introduction. We changed both panels, confirmed the list, started
  the game, saved and continued in a new process. In the Italian Options tests,
  X opened the confirmation with Cancel selected. Left and then A applied the
  edits. They persisted after an in-game save and a cold restart.
* Copies with `0xffffffff` and `0x32564700` kept those exact values
  through a change to Battle Effects, SAVE and Continue. A separate
  test changed only the latest bank's checksum on a disposable copy.
  With both banks valid, the game selected generation 113 and Original
  for TMs and HMs. With the latest bank invalid, the game displayed
  its warning and selected generation 112 and Custom.
* The English starter test gave the same Chikorita six IVs of 31 in
  Custom. In Italian, a wild Camerupt fought with identical stats in
  both trials. With the catch rule enabled, it received six IVs of 31
  on capture. With EV gains off, the test Pokémon kept its 500 EVs
  and earned 733 experience points. The control reached 504 EVs.
  An opposing Rattata had IVs of 6 in the control and 31 with the
  Trainer rule enabled. Both started with zero EVs, so this battle
  alone cannot show whether nonzero Trainer EVs would be cleared.
* Switching the machine rules in both directions preserved the count
  of TM01 across saves and restarts. A separate test used an older
  Italian code for 99 TMs on a prepared Bag. At 99 copies of TM07,
  Pryce could not give his reward. Giving one to a Pokémon to hold
  made room. The next conversation set the reward flag and registered
  his number. This remains a Bag limit.
* All eight field actions ran in Italian with the helpers. We tested
  Cut with and without its Badge or HM, selected Fly on HM02, cancelled
  the map and opened it again, and returned to land after Surf.
  The game refused to teach a move to a test Egg and refused to
  replace Surf in both modes. The separate ARM tests checked all
  eight HMs against replacement.

### Options timing

On the Italian build we used the same save, interpreter, software
renderer and inputs for all three tests. Values count DS refreshes.
The first command was rejected one refresh before the reported
threshold and accepted at that threshold.

| Measurement | 1.3.6 | Earlier 1.3.7 with automatic TM reuse | Selectable rules |
| --- | ---: | ---: | ---: |
| First Down accepted from entry | 76 | 76 | 75 |
| First touch to reopen after closing | 66 | 66 | 65 |
| Both screens black during entry | 57 | 57 | 56 |
| From both screens visible to accepted input | 1 | 1 | 1 |
| Upper screen settles after Down or Up | 7 | 7 | 6 |

The last comparison triggered a review of the animation. In the two
1.3.7 builds each press changed the upper screen exactly once and
left the lower screen unchanged. The eight sampled selection frames
matched outside the item counter, which now has 14 entries instead
of 12. At a fixed start time, one 19-refresh hold moved twice instead
of once. Starting on four consecutive refreshes showed the same
two repeat thresholds in both builds, 19 or 20 for the second
selection and 30 or 31 for the third. The phase shifted by one
refresh. None of the other five tested pages took longer to accept
the first command or the touch to reopen. These measurements exclude
display latency and the physical controller.

## Route 47

These detailed route tests predate Walk speed. See the
[current replay](#route-47-and-bedroom-checks) for the return through
the cave and [Hold R on Route 47](#walk-speed-rules-and-saves).

We reproduced a missed encounter on a French 1.3.6 test save **before
the battle**. On the tile below Mira the script compared the player's
height to zero. The game returns 10 there. The encounter now checks
for 10 and requires the Grunts' shared visibility flag to be clear. The map and the
event coordinates are unchanged. A comparison of all five languages
confirmed the same script change. The earlier investigation below
describes the failing controls, including why changing the height
alone could trigger a battle against invisible opponents.

On the French build with selectable rules we ran seven controls for
the encounter and its characters. We also loaded the native 1.3.6
save made on the blocked tile. **Step right once and back left** to
trigger the invitation. After the victory the Grunts left, the player
could move west and the path remained clear after a trip through the
cave. The game saved to generation 117. After a cold restart the next
encounter with Buck started normally. On a separate copy we lost
the battle, flew back and reached the battle menu again.

The first replay stopped one input sample earlier on the way back.
A second run repeated the exact button sequence of the earlier
candidate. All 44 changes of position followed the same path. Four
were observed one three-refresh sample earlier or later. All 13
checkpoints matched. Four of 26 screenshots differed at the animated
water along the screen edges. The native save matched byte for byte.
On the defeat route, recording the return walk again confirmed all
132 changes of position and all 54 screenshots. These tests cover
the reconstructed case. The reporter's game version, save and exact
sequence are still unknown. An already inconsistent set of event
flags can require separate diagnosis.

## Bedroom mailbox

See the [current bedroom check](#route-47-and-bedroom-checks) for the
two fresh starts with Walk speed installed.

The reported DSi setup was 1.3.6 from Hackdex, TWiLight Menu++ 27.25.1
and nds-bootstrap 2.17.0 with defaults and no cheats. The report
describes a purple and white flash after closing the PC, followed by
a freeze when leaving the room. We lack the language and ROM digest.

We repeated both routes once on the English build with selectable
rules, in separate melonDS processes on macOS, with empty saves and
cheats off. The girl walked directly to the stairs in one run and
closed the mailbox with B before leaving in the other. The first
downstairs position appeared 58 refreshes after the map change in
each case. Both runs continued through the conversation and a walk
downstairs. The 310 sampled pairs of screens around the mailbox
transition matched the earlier candidate exactly. No flash or freeze
was detected. We have no physical result from the maintainer's 3DS
or an independent DSi run. The [hardware procedure](../native-hardware-validation.md#bedroom-pc-comparison)
keeps the symptoms and platforms separate. No PC fix was applied.

## Existing saves and new games

In each language we checked the title, initial Plus setup and Options
for V1.3.7 and the first conversation and movement downstairs. Twelve
tests on ten different input saves passed 300 checks. Each used
Continue, the game's SAVE command, full process exit and Continue from
the raw save in a new process. The game wrote the alternate bank and
kept the previous bank. We checked party and box data, story progress,
Day Care, Pokédex, normal and expanded Bag storage and Plus settings
on the sampled files. The inputs included English and Italian saves
without settings, configured saves with expanded storage, two direct
1.3.6 outputs, an archived Italian save and examples in French,
Spanish and German. The original files remained unchanged.

## Additional field and storage checks

On an Italian test save on the island off Cherrygrove City, nobody
in the party knew Surf or Fly. We switched from Custom to Original,
saved and started the game again. Surf no longer worked. Turning
Custom back on let the player cross the water, land and take another
step. The team, Bag contents, storage and Plus settings survived the
save. This test began on the island. A separate approach from the
mainland ran into a wild Pokémon before landing.

For each language, ARM tests ran 197 combinations of field conditions
on 1.3.6 and 394 on the new build. Original matched the old behavior
in the paired checks. They covered access from the field, party
menu and the availability of Fly on HM02 in the Bag.
These tests simulated the service calls and
stopped at the confirmation prompt when an action was offered.

Separate tests called the compiled Bag check and PC delivery routines.
Across the five languages, 15 cases deposited a Pokémon, ten refused
a capture with both party and PC full, and five allowed a catch with
one open party slot and no room in the PC. These use synthetic data.
They do not measure Ball consumption or saving after a full-PC warning.

## Package and patch checks

The candidate ZIP contains 366 entries. Its SHA-256 is
`877078e695ac4bb2e4bc0334224a9657b1ccbc891c6056454c5e48942aa79512`.
The contract SHA-256 is
`f1490a83cd21fe0c75d6bb677df79300d431cee097131ae8c8e7b1828aebf81d`.

All 56 input images have a route to each of five outputs. The checks
covered 280 routes, including 25 older sources per language verified
through two projections. We reopened the ZIP and checked the five
updater manifests, checksums, 18 PDF guides, 15 cheat files and the
recovery of all five 1.3.6 outputs.

We extracted the five primary patches and applied each to a separate
HeartGold USA Rev. 0 input with SHA-256
`65f02a56842b75aa92d775d56d657a56fe3fa993550b04dc20704ab82d760105`.
We also checked the Italian updater from 1.3.6. For each of the six
routes the rebuilt delta matched the archived one. xdelta3 3.1.0 and
Rom Patcher JS at `3183884086825c3a57c72026234debcef1e2240c` produced
the expected ROM. Each decoded image matched the corresponding build
byte for byte. The decoded French game reached the first conversation
downstairs and accepted a movement command.

### Italian upgrade from 1.3.6

The hashes below identify the earlier package. Use the
[current ZIP and patch checks](#package-replay) for the Walk speed build.

We applied the Italian updater from the ZIP to the 1.3.6 Italian
image with SHA-256
`658ec6c1ce8e981e1d68b9ba8a06cf8da929b7ff6572af1e83988419701fb3f2`.
On the resulting game, a new game reached the first downstairs walk.
Two melonDS builds on macOS ran copies of the same archived save
through Continue, SAVE, a full restart and Continue again. Each
passed all 25 checks. The save advanced from generation 212 to 213
and kept the three occupied extension slots. Both runs produced
identical save bytes and the same 24 screen captures. This check
did not use a connected handheld or its current save.

## Optional codes on the selectable build

All five XML and MCH pairs passed the local Android XML and desktop
MCH reader checks. Each listed six existing codes and 25 nature
choices, with all 31 off. Choose only one nature. Leave shiny,
gender and other PID codes off during that test.

We tested the nature routines in ARM in all five languages. On
Italian melonDS a level 47 Camerupt had a different nature in the
control. Selecting Adamant produced an Adamant Camerupt that kept
all 236 bytes through SAVE and Continue in a new process. We also
ran each of the six earlier codes separately. The camera, outlines
and name checks sampled memory. They do not prove a visual effect
or a completed rename. Restart after turning off a code.

This does not qualify every third-party code or preserve activation
choices during a global import. On an older Italian catalog, ten of
519 entries referred to addresses also used by the changed Options
overlay. Their conditions did not match that overlay in the samples
we checked. We did not run those codes during overlay changes.

## Earlier candidate with automatic TM reuse

The following measurements and hashes belong to the earlier build.
It used the same version label and always kept TMs after a successful
lesson. Its package and ROMs differ from the build with selectable rules.
The Route 47 investigation and the original bedroom controls are retained
here so the failure and the scope of each repeat can be checked.

The earlier game manifest has SHA-256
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

### Route 47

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

#### Playing through the encounter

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

### Reusable TMs

The earlier recipe admitted nine disjoint edits.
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

### Bedroom mailbox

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

### New games and existing saves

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

### Optional codes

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

### Regression checks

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

### Package and patch checks

The local package contract
has SHA-256
`203566aa161325e11ad8c4873fd1cccf7f40c30a4286773c445d6a94ca60ac9e`.
The delivery receipt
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

#### Italian upgrade from 1.3.6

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

#### Recovery

The new ZIP supplied all four developer inputs. Its recovery deltas
and the USA backup restored all five 1.3.6 games byte for byte. After
updating the local delivery receipt, the documented command line
restored those same games separately from each ZIP. Verification using
the inputs recovered from 1.3.7 reproduced all five candidate images.

### Coverage limits

No physical DSi or 3DS result is available for this build. These checks
do not establish full playthrough or hardware compatibility.
