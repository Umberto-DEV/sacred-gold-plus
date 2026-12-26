# Sacred Gold Plus 1.3.6 field checks

Version 1.3.6 changes field code and the version displays. The five
images are identified by [game manifest](../../distribution/game-1.3.6.json) SHA-256
`e4023ad124853d3f9b7985cf30e32f52bc2007bd8907c1b3abca357eb82e6ed2`.
Earlier control runs and the rejected first build are identified below.

The final Italian build spent less time looking up poses in
[Fuchsia City](#fuchsia-city). In the previous directional loader
build, more terrain was ready by the time it reached the edge of the
screen on a northbound ride into Goldenrod. The southbound ride retained a small
gap already present in 1.3.5. A reversal also produced a one-frame
difference on a sign. The [movement tests](#bicycle-on-the-mac-interpreter)
distinguish the three results.

## Five game images

Each [1.3.5 input](../../distribution/game-1.3.5.json) passed its size,
language and SHA-256 checks before composition. The [builder](../../sgp131/release_136.py)
checked thirteen disjoint intervals and every intervening byte. Restoring
the thirteen input slices recovered each complete starting image. All
five lengths stayed the same.

The disk build and a separate run of `verify` produced the same
manifest as the in-memory composition. Verification compared every
output byte. An independent comparison with the five 1.3.5 inputs
found 125,059 changed bytes per game, including 123,870 in the two
compressed overlay regions and 1,169 inside the four ARM9 helpers.

Compared with the directional loader build, the final image changed
only inside the compressed file for overlay 1. The file table and
overlay directory remained identical. The file occupied 109,728 bytes
in both versions and differed at 61,484 positions. After decompression
only 18 bytes differed, all within the four-byte pose call and its
16-byte helper. The final decompressed overlay SHA-256 was
`a323d6e2f45c68c826059cf6c6a1d800c033a55475386402e07ce02bbdc7b17f`.

| Game | Bytes | SHA-256 |
|---|---:|---|
| EN | 152,786,844 | `244e574ab26055912f020af8201e28ff3f9dc10085a9e8e0e5b5b4a8d575612d` |
| IT | 159,029,760 | `658ec6c1ce8e981e1d68b9ba8a06cf8da929b7ff6572af1e83988419701fb3f2` |
| FR | 162,560,728 | `264afe016097ba7171293e55e2b19341e1ad78a74891a1c5ec2f47e773165e13` |
| ES | 162,490,072 | `f5cb9a4e626f48bc37e02cec7b926cce1b8055f27aca842de5274efc7263a1ab` |
| DE | 162,932,492 | `fd18fa681502dfc94bab7fd45b0ee7f48de2e1b57aea06ad3d124cf4519510b5` |

### Earlier controls

The starting point for the following reversals was the earlier directional
loader build, manifest SHA-256
`72429f8f4c2864cb828724b692d70dba46ea638519e16182f12825e822e8f42c`.
Its Italian SHA-256 was
`88fbeb2d26f8e3086278b48fcb40a87ca820abca5bdf06847634eeaa7a71a4e6`.
The reversals used two other local builds of the same version.

1. Restore the 156-byte task routine's zero preimage at file offset
   `0x125624` and the earlier 109,728-byte overlay 1. These were the
   only two ranges that differed, with 147 and 65,165 changed bytes
   respectively. This recovered the fixed-threshold build
   `56bb4d616ac6e1e2aaa90ebe18c731e6651dc77f670282ffd4de55baba3cbdbf`.
2. Undo the insertion at `0x125380` (556 bytes, 494 changed) and the
   two-byte Thumb branch at `0x125836` (`A3 E5` back to `00 6C`).
   This recovered the earlier Surf control
   `df11435005de0f1d64daf91e5edcd045db815c4497de51b9308177d5106a3d92`.
3. Restoring the eleven remaining input ranges reproduced the original
   [1.3.5 images](../../distribution/game-1.3.5.json) in all five languages.

The [path routine](../../features/overworld/passage.S) and its tables
occupy 556 of 576 available bytes. The remaining 20 bytes before Fly
were zero. Fly and the task routines occupy all 256 bytes before the
Surf and camera code. See the [reservation table](../arm9-reserve-reservations.md#field-code-in-136).

The file table has 513 entries. Exactly four files differed in every
language. Files 1 and 2 hold the two overlays. Files 167 and 175 hold
the Options resource and title graphics. The end of file 1 moved by 56
bytes. Every other boundary stayed fixed. The remaining 509 files were
byte-identical to their 1.3.5 counterparts. These include all scenery,
object models, animation resources, the Safari Zone preview and the
entire message archive. The original ground cover, shrubs, flowers
and Safari Zone objects are preserved.

A separate check on the first Safari Zone object compared all 830
message members, including the 62 entries in member 430. The object
name at index 14 and description at index 38 retained the original
text and line breaks in every language. The preview in file 169,
member 189, and the field texture in file 199, member 73, still use
the same 128 image bytes. The placement and removal script, its
prompts and the selector code and graphics also matched 1.3.5.

Static label checks covered the title tiles and tilemap, Continue
heading and Options version including the resource checksum. The final
ARM9 overlay table had SHA-256
`d61528cfc4d4cc377e57e6b943a5350882db094620d8ba53a0318beca3ec07e8`
in all five games. The menu descriptor held its CRC32, `19b6eac8`.
These checks cannot establish whether the menus actually open.

## Fuchsia City

The comparison used the final Italian game and the previous directional
loader build, whose SHA-256 starts with `88fbeb2d`. The latter supplied
the baseline for the [pose lookup](../field-rendering.md#poses-in-a-crowd).
The two versions have identical event, object and animation data. An
independent build from 1.3.5 matched the full 159,029,760 bytes of the
optimized test image.

From the Route 15 gate, walk west into Fuchsia City with the event active.
The test began with 14 Shellder and four Cloyster among 31 active objects.
One pass measured the walk from (1241, 422) to (1214, 407) over 334 VBlanks
at noon. A second used the same route after the event with nine active
objects. Both versions ran 167 field updates in each pass.

| Field state | Baseline cycles per update | Final cycles per update |
|---|---:|---:|
| Crowd present | 1,562,104 | 1,517,999 |
| After the event | 1,276,511 | 1,276,513 |

The counters sum the cycle charges of dispatched ARM9 instructions in
a local instrumented interpreter. They exclude skipped idle time. These
values measure the work of the emulated CPU. They cannot establish
hardware frame rates or an improvement of the same size on a handheld.
The savings with the crowd present were about 2.8%. The test did not
reproduce a prolonged severe slowdown.

A longer sample over VBlanks 326–975 included 325 main loop entries and
325 keypad reads on each build. It entered the pose call 6,928 times.
The final build took the short path 5,895 times. Total descriptor reads
at `0x023D2CB4` fell from 2,232,273 to 432,998. The conditional VBlank
wait ran 29 times instead of nine, accounting for 20 additional counter
increments while the number of main loop entries stayed constant.

The software renderer used runtime SHA-256
`a3f7385510eec9f66f669a63743e99d5097f4f9aa044c9b61b6cd6d1d8e17381`.
Three paired 426-frame tests delayed the initial movement input by zero,
one and two VBlanks. Each gate crossing included 123 frames of black on
both screens in both versions. All upper screens, positions, input masks,
object counts, main loop entries and sampled RNG states matched within
each pair. One lower frame differed in each pair when menu icons became
active, at relative indices 196, 197 and 196. The changed areas contained
1,599, 1,447 and 1,447 pixels. Both builds showed the same complete menu
on the following frame.

| Route including the gate | VBlanks | Three-VBlank intervals in town, before → after | RNG values in order, including initial state |
|---|---:|---:|---:|
| Walk | 5,282 | 1 → 0 | 334 |
| Run | 3,088 | 1 → 0 | 195 |
| Bicycle | 3,501 | 11 → 11 | 212 |

The walk lost a single three-VBlank interval at index 1,263 and the run
lost one at 2,109. With key changes scheduled by VBlank, subsequent input
reads fell at a different phase of movement. The walk kept its sequence
of tiles. On the run, one reversal reached X 1201 instead of X 1202 on
row 416, adding a step west and another back. The sequence of RNG values
matched in all three pairs, with timing differences on foot. On the
bicycle, the position, RNG and upper screen matched at every sample.

In a second comparison, releasing the direction one VBlank earlier on
the final game kept the turn on the same tile. The walk held Down for
79 instead of 80 VBlanks. The run held Left for 271 instead of 272.
The comparison shifted the baseline by a single sample from index
1,265 on the walk and 2,111 on the run. Both complete screen images,
input masks, positions, active object counts, main loop entries and
polygon counts then matched from 326 through 5,280 on the walk and
326 through 3,086 on the run. The two walks covered 308 steps each
with 1,144 requests in order. The two runs covered 306 steps each with
1,141 requests in order. These comparisons isolate input timing.
They do not establish an end-to-end playthrough of all three Cloyster
encounters.

## Earlier loading and movement tests

The following Mac and Android scene tests used the directional loader
build identified under [Earlier controls](#earlier-controls). They
precede the final change to the pose lookup. These scene recordings
cover the loader, camera and moves before that change.

[Overlay 1](../field-rendering.md#camera-movement-and-loading) occupied
109,728 bytes compressed and left 352 bytes before the next allocation.
The decompressed SHA-256 was
`f94361619edaa52a493b53e28d6b2d127034830c1c9885b4ae634a3cdfc3f215`.
Restoring twelve sites inside the decompressed code recovered the
1.3.5 overlay. Overlay 2 kept its 42,700-byte slot. Both overlays and
all four ARM9 routines matched their expected code on readback.

### Bicycle on the Mac interpreter

The Italian games used software rendering on runtime
SHA-256 `a3f7385510eec9f66f669a63743e99d5097f4f9aa044c9b61b6cd6d1d8e17381`.
The original test of the directional loader used an Italian image built
from the fixed-threshold control. Its complete SHA-256 matched the new
Italian build from 1.3.5. The comparison reused the six recordings, Fly
and mixed movement only after checking the game, save, runtime, RTC,
inputs, coordinates and trace identities.

Start counting at zero on the first frame with the direction held.
Use the full 256 × 192 upper screen, including repeated frames. Count
a pixel as near-black if all three color channels are at most 8.

| Route | VBlanks | Visible advances in each game | Frames with different pixels | Largest reduction in near-black pixels |
|---|---:|---:|---:|---:|
| Route 34 Day Care north into Goldenrod | 355 | 172 | 42 | 958 |
| Goldenrod south | 352 | 174 | 0 | 0 |
| Cianwood south from Suicune | 180 | 87 | 0 | 0 |

An advance requires changes at more than 400 points on **each** side
of the upper screen. Sample every third pixel starting at X 3, Y 36,
using X up to 98 on the left and X from 155 on the right. For these
three routes, every upper-screen hash matched the measured sequence
of the fixed-threshold build for the first and third routes and 1.3.5
for the second. Advance indices matched 1.3.5. The northbound route
still had game-loop intervals of three VBlanks at 249 and one at 252.

On the northbound route, 13,158 near-black samples across 42 frames
gave way to terrain. The largest reduction came at 106 and 107, where
958 pixels in the upper left showed the road and fence. On the way
south, **six near-black pixels at the lower edge remained at 87 and
88**. They were present in 1.3.5 and absent from the fixed-threshold
control. All 352 southbound images matched 1.3.5. No new terrain gap
was observed on these routes.

Three additional routes started northbound at X 358, Z 411. At the
first turn, reverse south to Z 405, then north and south again.
For the lateral route, continue to Z 340, then ride east to X 375,
west to X 347 and east to X 374 before turning south.

| Route | VBlanks | Frames with different pixels | Added near-black pixels | Removed near-black pixels |
|---|---:|---:|---:|---:|
| Turn at Z 395, then Z 364 | 428 | 32 | 0 | 12,160 |
| Turn at Z 387, then Z 345 | 490 | 113 | 1,757 | 26,874 |
| Lateral route | 680 | 132 | 3,414 | 16,528 |

The counts sum all paired upper screens. The added near-black pixels
were on pedestrians. All six routes, totaling 2,485 VBlanks, matched
1.3.5 in update intervals, input masks, actor counts, map and tile.
Peak polygon counts agreed, reaching 677 on the lateral route.

**The second reversal failed the image comparison with the
fixed-threshold build.** At sample 427, 39 pixels on a sign differed
on row 8 between X 5 and 133. None became near-black. The row matched
1.3.5 at 426, one sample earlier. The rest of the 490 images matched
that control. This comparison still fails even though the terrain
test found no new gap.

### Blackthorn City exits

The fixed-threshold build failed the Poké Mart exit check in the
original run and a separate replay. At local Z 16, it loaded members
104, 105, 106 and 107 of archive 194 instead of 106, 107, 108 and 210.
The update at sample 113 took 29 VBlanks instead of 28. It included
36,208 extra bytes from that archive. The same build also produced
a different opponent after the Pokémon Center exit. This is why the
directional loader selects the original neighbors on entry and keeps the
original transfer schedule outside northbound requests.

The Italian Poké Mart replay starts at runtime frame 3,909. In both
1.3.5 and the directional build the map changed from 292 to 89 at sample
97. Both displays were black from 84 through 211 inclusive, meeting
the original limit of 128 VBlanks. The runs visited the same 50
positions with eight actors inside and nine outside. The long
update at 113 took 28 VBlanks in both. At the Cianwood exit the
duration returned from 135 to the original 131 VBlanks. The longest
update there was 32 VBlanks in both games.

### Natural encounter and capture

The battle route leaves the **Pokémon Center** on map 293. It
reaches Blackthorn on map 89 at frame 3,961 and Route 45 on map 47
at 4,675. The Poké Mart exit above uses a different starting map.

The two natural encounter comparisons used the same inputs within
each pair. The second started the battle menu sequence one VBlank
later. The first pair reused the byte-identical Italian trial, the
second used the game built from 1.3.5. Both games encountered a level
47 Camerupt in each pair. The first valid battle RNG value was
1,893,978,386. All five sampled RNG values, the five checkpoints,
active slots, 17 menu settling times and 23 captures per run matched.
The runs lasted 9,872 and 9,873 VBlanks. The fixed-threshold build
had produced a level 46 Grumpig on this route. These two pairs check
one encounter under controlled conditions.

**The original capture comparison failed its distinct-screen test.**
It compared the lower display at the end of four windows. The last
window includes the whole first throw, the opponent's turn and the
return to the command menu. Its final frame, 8,218, showed the same
lower display as the initial command menu at 6,204 on both games.
The result remains negative. The item selection itself is visible
earlier, at 6,582.

A separate review used the same two 11,574-VBlank recordings. It
compared the command menu, Bag, Ball list and selection at 6,204,
6,370, 6,496 and 6,582. All four lower screens were distinct within
each game. The Poké Ball failed and Camerupt used Earth Power. The
command menu was back at 8,207 with 112 HP left, down from 163.
The Master Ball was selected at 8,580 and the catch was confirmed
at 9,446. The two games agreed on all 20 full captures, 6,502 sampled
screen comparisons, item counts, sampled RNG values, five checkpoints
and final position on map 47 at X 647, Z 216. This establishes the
outcome of that recorded encounter. The original automated comparison
still fails because it samples the return to the menu.

### Mixed movement on the Mac interpreter

The longer sequence on map 76 covered 1,377 VBlanks. Both games
visited the same 98 positions in order. Of 97 changes of position,
85 occurred at the same sample. The directional build was one VBlank
late on four changes, five late on another four and two early on
the remaining four. Positions differed at 32 samples in total.
The steady bicycle runs alone would miss this timing difference.

### Bicycle on the Android core

The Android test used an API 35 ARM64 guest with 4 KiB pages.
The Italian images ran on core revision `18a82444`, with replay
executable SHA-256
`d2bd04decd0acf39a5f31bf5b39bb5b5b014f09ef9d4b90d9ff6c294348ddb97`.
The input, save and clock matched within each pair. The guest recorded
every VBlank, including repeats. This measures the game before display
presentation. It cannot establish physical input latency. The core used its JIT
and the software renderer at 1×. The tests used noon on September 5,
2026.

Count near-black pixels connected by a horizontal or vertical path
of near-black pixels to any edge of the upper screen. Sum the counts
over the whole run. For movement, sample every third row and column
in the two side strips, then repeat with a one-pixel offset on both
axes. All four samples must exceed 400 changed points to count an
advance. Check intervals between advances as well as totals.

| Route | VBlanks | Visible advances, 1.3.5 → directional | Edge-connected dark pixels, 1.3.5 → directional |
|---|---:|---:|---:|
| Day Care north | 355 | 171 → 170 | 13,062 → 0 |
| Goldenrod south | 352 | 173 → 173 | 12 → 12 |
| Cianwood south | 180 | 87 → 87 | 0 → 0 |

On the northbound run both games had a three-VBlank interval at
134–137. The directional build had two more at 203–206 and 268–271. The 170
matched poses had delays of zero, one and two VBlanks in groups of
96, 32 and 42 respectively. The two other routes kept the same
intervals throughout. The improved coverage on the northbound route
comes with a delay of two VBlanks by the last matched pose. The last
pose of the original game has no match within the recorded window.
This run falls short of identical cadence.

On the southbound Goldenrod route, every pixel on both displays
matched 1.3.5. At 87 and 88 the six black pixels were at X 0, Y 174–179.
The fixed-threshold build showed RGB (36, 36, 36) there. In total,
the two builds differed by 2, 2, 16 and 16 pixels at 85–88 on this
route. The Cianwood replay matched all 360 panels in both controls.

The second reversal used 116 VBlanks north, 70 south, 240 north
and 64 south. The fixed-threshold and directional builds matched all
980 Android panels. Compared with 1.3.5, 356 of 490 upper panels
and all lower panels matched. The five poses around the sign at
425–429 on the Mac occurred at 427–431 on Android for 1.3.5 and
428–432 for the two newer builds. Android repeated the entire
previous upper screen at the middle pose in each game. This does
not reproduce the isolated 39-pixel discrepancy on the Mac.

The table reports process CPU milliseconds per emulated DS second
and elapsed milliseconds for a single call to the frame routine.
It uses one unpaced run per image, excludes presentation and buffer
writes and counts all repeated frames. Capturing a frame may influence
the following call. Timing differences between runs do not establish
a speedup.

| Replay | 1.3.5 CPU | Directional CPU | Directional median / p95 / p99 / max |
|---|---:|---:|---:|
| Day Care north | 147.92 | 144.69 | 2.516 / 2.942 / 3.221 / 3.668 |
| Goldenrod south | 150.60 | 144.43 | 2.491 / 2.878 / 3.034 / 3.957 |
| Cianwood south | 156.89 | 154.41 | 2.637 / 3.118 / 3.272 / 3.456 |
| Second reversal | 141.99 | 142.73 | 2.500 / 2.899 / 3.049 / 3.229 |
| Fly | 105.48 | 101.91 | 1.677 / 3.191 / 3.387 / 4.000 |
| Surf west | 125.66 | 121.72 | 2.104 / 2.420 / 2.488 / 3.100 |

No frame call exceeded the 16.715 ms DS period. The maxima within
one VBlank of the two new waits were 2.816 and 2.511 ms. A short
host call can still return a repeated image.

### Fly on the Italian games

The 1,371-VBlank interpreter replay from map 67 to map 76 covered
landing and the first step, with 369 captures. Inputs, map, player
coordinates, camera, actor counts and loop counters agreed with
1.3.5. Unlike the fixed-threshold build, this run required no shift
in frame numbers for the landing comparison.

The foot check uses a front-facing pose with both shoes visible.
Match the 18 × 6 dark contour at X 119–136, with all channels below
40, and discard absent or ambiguous matches. In 1.3.5 the bottom row
was 98 at 1,063–1,100 and 1,139–1,142, then jumped to row 90.
In the directional build the same contour stayed at 90 during 1,063–1,100 and
1,139–1,212. The eight-pixel jump in this pose disappeared.
The check excludes poses where the contour cannot be matched.

For color, compare X 124–132 and rows 19 through 6 above the bottom
of the shoes. All 14,112 RGB samples in 112 matched pairs were
identical between games at the same instant. **The trainer still
brightens slightly when the 2D layer gives way to the 3D field.**
At 1,142–1,143 the yellow on the hat changed from RGB (251, 178, 32)
to (255, 182, 36) in both games. This is a noon sample on one route.
The correction changes vertical placement and keeps both palettes.

On the Android core, the lower display matched 1.3.5 for all 1,371
VBlanks. The upper display differed at 675–852 and 1,045–1,158.
During the landing window from 963 to 1,212, all changes were inside
X 86–167, Y 32–139. The best two-screen alignment at 1,025–1,036 and
1,174–1,175 required zero offset. All 12,096 color samples matched
in the 96 comparable poses in that window. Across the entire replay,
all 27,972 samples matched in 222 poses, including those 96.

### Surf on the Android core

The directional build matched all 1,514 panels from the
fixed-threshold game on a 757-VBlank replay. This allows the
same pose masks to be used on both. The earlier Surf control
in the table is the build before the new path routine. On the west-facing shore the lower screen matched
throughout. The upper screen differed only at 435–504. Count overlaps
between the opaque pixels of the two detected poses. For the interior
check, remove two outer layers on each mask using eight neighbors.

| Upper screen, samples 435–504 | 1.3.5 | Earlier control | Directional |
|---|---:|---:|---:|
| Total overlapping points | 11,558 | 6,374 | 14 |
| Most overlapping points in one frame | 237 | 137 | 4 |
| Total interior overlaps | 3,768 | 1,408 | 0 |
| Fewest yellow hat pixels visible out of 31 | 0 | 31 | 31 |

All 14 remaining points were on the outline at samples 435–438.
At sample 466 the follower's pose started 26 rows above the trainer's
pose, compared with ten on the earlier control and zero on 1.3.5.
At 434, before the move changed, all three images already had 13 points
of contact. On the current route the follower moves out to the side
before passing the trainer and rejoins the path at the water.

For a separate visibility check, allow a projected row or column to
repeat once. Require every source row and column to be represented.
Of 24,148 opaque samples, 88 had a different color from the pose.
Each matched the same screen location in both earlier games. Fourteen
were on the trainer's outline and the remaining 74 were in the splash
area. This test covers a single follower and approach.

On the Mac interpreter, a separate westbound Surf replay found a
geometry counter difference on the following step to the right.
At sample 765 the running vertex count read 355 versus 351 in 1.3.5.
Both reported 193 rendered polygons. The input, path and game counters
agreed. This sample fell outside the movement animation and between
the stored images. The counter alone cannot establish a visible change.

## Menu regression in the rejected build

The first five games had manifest SHA-256
`282fb6743941bf6fb00a221558acd59d96264213b3c5b67cd217bcb7005be7f2`.
On the English and Italian advanced saves, selecting Options or the
Guide returned to the field. The [shared loader](../field-rendering.md#keep-options-and-guide-working)
checked the modified overlay table against the old CRC. In all five
languages the table had CRC32 `29ef9042`, while the descriptor still
held `28fdc7a4`.

In isolated English and Italian trials, correcting just that four-byte
word restored Options, the Guide list and a Guide entry. All three pages
matched on reopening during each 11,634-VBlank replay. Restoring the
old word recovered each rejected image exactly. Those trials diagnose
the original defect. They do not qualify the final build above.

## Save compatibility and menus

The final five images completed ten raw-save trials using eight distinct
inputs. English and Italian each covered a legacy save, an advanced save
from 1.2.2 and a save written by 1.3.5. French, Spanish and German each
had one trial. An additional Italian save completed the set of ten.
Five trials used saves without Plus settings. The five with Plus settings
each included three occupied slots in the expanded Bag.

Each trial started with Continue on a separate copy. A native SAVE
selected the other bank and advanced the generation once. After a full
exit, a fresh process loaded the saved game through Continue. The save
bytes still matched the post-SAVE copy after that restart and again
after browsing the menus. All 25 checks per trial passed, including
party, storage, inventory, progress and settings. The input files
remained unchanged. A separate Italian upgrade check on a ninth input
also passed all 25 checks.

The ten trials produced 240 two-screen captures. All 240 matched the
corresponding images from the previous directional build. Options, the Guide
list and a Guide entry matched their respective screens on reopening
in each trial. The title, Continue and Options displayed 1.3.6 in all
five languages. The [four gallery captures](../../../images/captures.json)
come from the English and Italian 1.3.5 save upgrades. Each matches
the corresponding advanced-save screen. The two Options images changed
since 1.3.5. The Guide pages were recaptured and matched the old images
byte for byte. These checks cover the tested saves and menu paths.

Five additional first starts, one per language, reached the opening
room and accepted movement. Across 103,798 VBlanks, the 75 recorded
screens matched their counterparts from the earlier directional build.
The save and first-start checks used the Mac interpreter with software
rendering. Installing the Italian game on a handheld was a separate
file check. It supplied no game timing data.

### Continue at Vermilion Harbor on Android

On two ARM64 Android guests, the earlier directional build reached the
harbor in Vermilion City through Continue. The app and core pairs were `662c6839` /
`83d443c5` and `e89fda39` / `18a82444`. At the start and end of each
observation the 256 × 192 upper screen matched a frame in the 720-VBlank
1.3.5 reference. Each 3 × 3 display block was uniform. On the second
guest a native save changed the test copy. A new process loaded that
copy and returned to the harbor, with two more matching screens. The
saved bytes stayed unchanged during reload. Commands here followed host
time, so the matching frames can occur at different indices. These
checks do not cover a physical device.

## Verification scope

The four focused test modules ran 27 methods without skips in the
53-method field group. The cases
include Thumb execution of the row and direction selection, the
collision reader at the 1,024-byte cutoff, a blocked follower route,
table bounds, camera and movement inputs, menu descriptor changes,
a competing checksum write and missing, extra or substituted edits.
The pose checks covered all 65,536 unsigned 16-bit IDs and three wider
values. An additional Italian check compared the return from the original
and optimized calls for the 901 table entries and special ID 194.

| Suite | Collected | Methods executed | Skip events | Result |
|---|---:|---:|---:|---|
| Class A | 4,566 | 4,015 | 605 | Pass |
| Class B | 740 | 174 | 726 | Pass |

The [test runner](../../run_tests.py) counts method execution separately
from skip events, including skips inside a method. Missing historical
fixtures account for many skips. The results only cover the checks that ran.
