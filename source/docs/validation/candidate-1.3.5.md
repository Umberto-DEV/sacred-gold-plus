# Sacred Gold Plus 1.3.5 on macOS

These December 25, 2026 checks cover the [five game images](../../distribution/game-1.3.5.json)
with manifest SHA-256 `56372c1737b02d733bc86b91696b40822c63d5b74dbe0da21ebd71d6dd2b775b`.
Follow [Build and stage 1.3.5](../update-workflow.md#build-and-stage-135)
to reproduce them from the five published 1.3.4 images. A second composition
matched every byte on disk. Each language passed the title tile and map
checks, Continue prompt, Options label, resource and overlay checks.

## Menu input

The first reference is the published 1.3.4 build. The second is the
[December 24 build](../../sgp131/data/menu-trial-1.3.5.json). All three
runs started after Continue with the same advanced Italian save, menu
input script and emulator executable. Each number counts DS frames
to the first accepted command or touch. The same input failed one
frame earlier. The Trainer Card had a separate black-screen test.

| Page | Command 1.3.4 | Dec 24 | Dec 25 | Touch on reopening 1.3.4 | Dec 24 | Dec 25 |
|---|---:|---:|---:|---:|---:|---:|
| Bag | 89 | 86 | 79 | 102 | 98 | 93 |
| Party | 75 | 75 | 70 | 98 | 93 | 89 |
| Pokédex | 72 | 71 | 69 | 101 | 95 | 92 |
| Pokégear | 74 | 74 | 72 | 96 | 91 | 87 |
| Options | 100 | 78 | 76 | 75 | 70 | 66 |
| Guide | 102 | 85 | 84 | 76 | 69 | 66 |

The following request counts compare December 24 with December 25.
Switching pockets took 120 cartridge requests, down from 261. The pause
fell from eight frames to six. Returning to the field from the Bag took
488 requests, down from 816. The middle pause fell from 24 frames to 20.
The Trainer Card showed black for 53 frames on entry, down from 58.
The requests count calls before cartridge caching. They do not measure
physical reads, host CPU use, free RAM or sustained frame rate.

The glyph cache occupies 1,088 bytes in the reserved bridge. The Options
and Guide payload in overlay 54 shrank by 28 bytes to 64,556 bytes.
The compressed image takes 60,392 of the 60,876 available bytes. All five
ROM lengths stayed the same.

## Options and Guide memory

Each page asks the DS for one child heap. Options reserves 128 KiB
instead of 192 KiB. The Guide reserves 224 KiB instead of 256 KiB.
They run separately. The savings cannot be added together. The
emulator still provides the same DS memory.

The first version tested on December 25 used the original reservations.
Its manifest was `71217887a158a9bcf735a444372e863db3c22de59d88bf3bfef57b672d17537d`.
The smaller reservations changed eight bytes of the resident bridge,
leaving its four entry points in place. All other changes against that
version were confined to the scene module, its endpoints, checksums
and callbacks. The original build profile still reproduces the earlier
bridge and overlay. The Italian trial matched the final Italian image
byte for byte.

On the same Italian input, reducing the reservation moved the first
accepted command in Options from frame 77 to 76. The first fixed
reopening attempt went from 65 to 66. Repeating the closing input
after zero through five extra idle frames gave 65, 66, 65, 66, 65, 66
with the larger heap and 66, 65, 66, 65, 66, 65 with the smaller one.
Both averaged 65.5 frames and took at most 66. The two screens matched
on successful reentry. A second trial with 136 and 232 KiB measured
the same pattern as the smaller allocation.

The [build check](../../sgp131/update.py) counts the live allocations
in [scene.c](../../features/ui-native/scene.c) and the five background
blocks shared by the two pages. It includes a 56-byte heap header,
32 bytes per block and a final 16-byte free block header. These are
the calculated free payloads after loading, in bytes.

| Language | Options | Guide |
|---|---:|---:|
| EN | 9,768 | 17,744 |
| IT | 9,100 | 16,308 |
| FR | 8,328 | 10,480 |
| ES | 9,076 | 14,916 |
| DE | 8,860 | 11,656 |

Using one saved game per language, a separate check read the heap 38
allocation table in DS memory. It observed 1,612 frames in each run,
opening and closing each page twice and entering a Guide detail.
The peaks were eight, nine, eight and nine live allocations in that
order. Reading the block headers on each open page gave exactly the
free sizes above. Entering the detail kept the same allocation layout.
After each exit the heap was inactive with zero live blocks. This
sampling cannot exclude allocations released within a single frame.
The smallest margin above the build limit is 136 bytes in French
Options. Recheck it before adding any shared UI text or graphics.

A larger resource must still leave 8,192 free bytes per scene. Tests
exercise both limits, four-byte overflow, bad alignment, foreign bridge
bytes and moved dispatch entries. The ARM heap tests reject each
profile's sizes in the other profile, then create and destroy both heaps.

## Bag, battles and fishing

The [pocket routines](../../features/capacita-borsa/order.S) handle normal
insertions and compaction in place. The slow path keeps native swap order
for ambiguous data. Counting Thumb instructions in an isolated call with
102 stacks, moving the last TM to the front took 75,661 instructions in
the reference, 77,010 in the earlier trial and 2,063 in this build. Of
26 cases, 24 used fewer instructions than the trial. Two unusual inputs
needed 37 and one extra instruction respectively before returning to native
code. These counts apply to the routine alone.

The 102-stack case tests capacity. The candidate's item table has 100
distinct TM/HM IDs and 64 Berry IDs. Inserting the smallest ID last with
two trailing empty slots took 74,833 instructions in the native TM/HM
routine and 2,037 here. The corresponding Berry counts were 31,777 and
1,315. A separate model checked 13,486 cases against native ordering and
compaction rules. It found no differences and detected all three deliberate
changes to the model. The optimized path covered 21,390 modeled single
insertions, merges and removals starting from packed, ordered pockets
with unique IDs. Unsorted imports can still need the slower routine.
These synthetic cases cannot predict how often that happens in play.

On the Italian save, all 36 inventory snapshots agreed. After discarding
and transferring items, a native save and a cold restart preserved all
486 standard and 108 extra slots and both registered items. Both copies
of the extended inventory matched. The battle inventory tests exercised
the real ARM9 and overlays in all five languages with simulated services.

The timed capture test against Camerupt reproduced the 20 captures and
6,502 samples of the extended battle sequence. The extra wait lets the
opponent finish its move. Different load times can change which wild
Pokémon appears with the same inputs. Missing a bite now releases the
pending encounter and allows a switch from Classic to Pro.

## Options and Nintendo WFC

Help, L/R, cancellation, discard and reopening passed in all five
languages. Two synthetic records with valid checksums selected an older
value of 3 and a newer value of 1. The Italian screen showed Conn. 2
before the fix. It now matches the screen for 0, Originale. Cancelling
left 1 in RAM. Applying Conn. 3 changed it to 3. No normal menu command
was found that writes 1.

In the isolated ARM test, applying a change from Original to Conn. 2
took 20,210 instructions instead of 22,625. The final validation still
checks both the saved owners and the requested settings. The 60 startup
cases and 384 simulated WFC combinations cover local selection and
fallback. With an explicit choice of 2 or 3, Mystery Gift requests slot
1. If a requested slot is missing, the first configured slot wins.
Original leaves selection to the game. Two internal calls from overlay 0
preserve the current choice. The ARM regression test checks both actual
return addresses and an unknown caller after selecting Mystery Gift and
the GTS. In the static model, treating Mystery Gift as a general service
changed 10 cases. Removing the fallback changed 72. Treating 1 as slot 2
changed 84. A configured profile with an empty network name can be
selected locally and still be skipped by the native search. No live
server was contacted.

The second compilation moved 18 tested UI instructions and a literal
in overlay 54 by eight bytes. The paired symbol maps and decoded
instructions confirmed the new locations. The two return addresses
in overlay 0 did not move. Rechecking all five final images reproduced
the 384 comparisons and the three differences above.

## Starting and continuing a game

A cold launch with no save reached the first conversation with Mom in
each language. After the conversation the same character walked in the
downstairs room, map 63. Italian and French reached tile (3, 7) from
(3, 3). English, German and Spanish reached (3, 5). In the first French
replay, Down arrived while Mom was still walking. Waiting another 360
frames before the same input let her finish. The delay is a test window.
The minimum wait was not measured. On the final images all 75 captures
matched the successful runs from before the heap adjustment.

Eight raw-save runs used separate copies. The set covered a save without
Plus data and an advanced save in both English and Italian, one save in
each of the other three languages and another Italian save. Each passed
25 checks through Continue, an in-game save and a cold restart. The
checks include party, PC storage, inventory and settings. The input
files were unchanged. The cold and post-menu exports matched the saved
bytes. Opening and reopening Options, the Guide and its first entry
produced identical pictures within each run. The title, first-use prompt,
Options and Guide pages were also inspected in all five languages.

## First step and field movement

With a fixed start, both December 25 builds took one extra frame for
the first step on Route 34 and in Blackthorn City compared with the
December 24 build. The first changed screen sample came one and three
frames later respectively. A pixel can also change when an NPC moves.

To isolate the input phase, the test repeated the direction at offsets
0 through 15 on each route, first with the December 24 build, then
before and after the heap adjustment. All three builds changed coordinates
on the ninth frame in eight runs and on the tenth frame in eight runs.
In every case the change came eight frames after the first observed
game update. The earlier or later update alternated with the offset.
Both Route 34 crossings kept two-frame intervals. Leaving the Blackthorn
Mart took 128 black frames on the new build and 131 on December 24.
Neither the December 24 nor the December 25 runs showed a gap longer
than two frames on the measured uninterrupted walks and bike rides
in northern Goldenrod.

A fresh comparison against 1.3.4 replayed five routes with the same
runtime, scripts and saves. The number of longer visible gaps fell from
four to zero on foot and from three to zero on the bike. Leaving the
Blackthorn Mart took 137 black frames in 1.3.4 and 128 here. On
Route 34 the longest update intervals at the first step and the two
crossings fell from 8, 4 and 4 frames to 2, 2 and 2. All 57 recorded
positions and the counts of active objects matched. The five route
reports before and after the heap adjustment agreed.

The asset trace counts events at ARM9 address `0x020DD754` after the
3,908-frame startup. Each row covers the entire input script, including
70 idle frames at the end. The numbers are specific to this call site.

| Route | 1.3.4 events | 1.3.5 events |
|---|---:|---:|
| Route 34 | 313 | 165 |
| Northern Goldenrod, direction changes | 187 | 184 |
| Blackthorn Mart exit | 1,669 | 697 |
| Walking | 142 | 126 |
| Cycling | 132 | 114 |

The first December 25 build (manifest starting with `71217887`) repeated
eight of the earlier 37 locations against the December 24 build. The maps
were New Bark, Cherrygrove, Cianwood, Goldenrod, Olivine, Vermilion,
Fuchsia and Saffron. All eight entry
sequences spent three or four fewer frames in black. Object counts
matched, and the sampled walks within each town had no gaps longer
than two frames. The test included six road crossings and two gates.

The final images repeated four of those locations in Italian. Each
run left the same building and followed the same five paths per town.
The 193 common steps inside the towns kept a maximum interval of two
frames. The black frames below cover the transition from indoors.

| Town | Steps | Objects on both builds | Black frames Dec 24 | Black frames Dec 25 |
|---|---:|---:|---:|---:|
| New Bark | 52 | 5 | 86 | 83 |
| Cherrygrove | 56 | 5 | 132 | 128 |
| Vermilion | 53 | 21 | 132 | 128 |
| Fuchsia | 32 | 31 | 132 | 128 |

With the initial input timing, the first step came one frame earlier
in New Bark and one frame later in the other three towns. For a second
test each build booted separately in each town. A temporary state from
that same boot provided an identical start for four input delays from
zero to three frames on all five paths. The 160 attempts gave matching
timing distributions on every path. Measured from the first observed
game update, the step took two frames when continuing straight or
eight when turning. Each zero-delay attempt reproduced the original
step timing. These states were used only to compare input delays.
All save compatibility tests used raw saves.

Entering Vermilion from Route 6 or Fuchsia from Route 18 still had a
three-frame interval on both December 24 and December 25. On 1.3.4
it took four frames. In each case it started one frame after entry.
The observed paths do not trigger a new pair of terrain
reads at that point. The samples cannot distinguish pending work from
the timing of the area change within a frame.

## Cherrygrove City

Walk west from the Pokémon Center to the beach. The comparison used
the Italian build on map 67, X 538, Z 398, facing left. The control image
reverted only the 117 differing bytes in the shore textures and palettes.
Restoring them reproduced the exact candidate. This separates the foam
from changes in animation phase caused by faster loading.

At noon, 6 pm and 10 pm, the test compared 110 pairs of full frames per
clock, sampled every four frames. In each series, 86 upper-screen pairs
differed, by up to 1,070 pixels. The remaining 24 pairs matched, as did
every lower screen. The two evening runs used the live SaveData pointer
and array 5 offset to check all 540 sampled positions per run. The older
observer's fixed address pointed at unrelated data at those two times.

The other seven area palettes yielded identical RGB555 values across
43,008 texels. Over 1,080 simulated updates the shared animation bank
still made 617 requests for 202,240 bytes, with a peak of 2,048 bytes
per update. This effect uses the DS display resolution and existing
transfers. It adds no new rendering pass.

## Code and distribution checks

The complete run of `source/run_tests.py` required the compiler and
used both the December 24 images and the final five images for the
menu and battle tests. All 176 Class A suites and 75 Class B suites
finished without failures. The runner counts skipped subtests separately.
An unavailable historical image can skip several subtests in one method.

| Class | Collected | Methods run | Skip events |
|---|---:|---:|---:|
| A | 4,533 | 3,982 | 605 |
| B | 740 | 179 | 721 |

### Release ZIP

The [package contract](../../distribution/release-1.3.5.json) covers all 230
direct routes. Five primary patches are also listed under Optional-Updaters.
They take the same unmodified HeartGold USA (Rev. 0) source. The other
225 routes accept the 45 supported Plus inputs, including both 1.04 camera
variants, both 1.2.2 editions, both sets of 1.3.2 and all five 1.3.4 images.

| Source evidence | Inputs | Routes | Check |
|---|---:|---:|---|
| Complete files | 31 | 155 | Full source and target SHA-256 and length, xdelta3 and Rom Patcher JS |
| Published updates [composed through 1.3.4](../../distribution/README.md#135-single-download) | 15 | 75 | Both decoders on each of two projections, source range checks and full target comparison |

The complete files comprised the USA backup, 17 Plus images reconstructed
from the older USA deltas, eight more from the corrected 1.3.2 and 1.3.3
USA patches, and the five 1.3.4 images. For the other 15 inputs, the proof
relies on the authenticated 1.3.4 package and its original source validation.
No complete copies of those 15 historical files were used in this run.
As a control, the same composition procedure was applied to German 1.3.3.
All five resulting patches were then decoded against the complete German
image and matched the five expected targets with both decoders.

The final ZIP has 311 members and 1,006,442,111 bytes. Its SHA-256 is
`1fbb942c3853c9f8fed1cf8ef6c2a7ee5a228ea1b3fed3ee97cee1731830aed5`.
A second pass reopened both inventories, checked CRCs and every member's
hash, checked the five localized tables and reapplied the five primary
patches from the closed archive. The 18 PDFs contain 286 pages. The eight
standalone English guides regenerated byte for byte. The ZIP also contains
15 localized cheat files and the four hash-pinned developer inputs.
Restoring each predecessor from the USA backup and the 1.3.4 ZIP reproduced
all five build inputs. The game images match the ones tested above.

### Earlier package trial

Before the USA-only change, 115 of the former 250 source and language
pairs had complete-file tests. The remaining 135 included 20 direct paths
from European retail editions, which are outside the new contract. The
earlier English preview and four pairs of translated drafts were separate
layout checks. The final package results above supersede those counts.

## Test environment

The software renderer ran on macOS with the melonDS interpreter, FreeBIOS
and generated firmware. SHA-256 identifies the local executables.

| Checks | Runtime SHA-256 |
|---|---|
| Menu timings, field, battle and new game | `a3f7385510eec9f66f669a63743e99d5097f4f9aa044c9b61b6cd6d1d8e17381` |
| Raw-save matrix and Options screens | `81e58a86e3d055696d7a661eca9e91e9e23f7a06a1dcd862badd78d4c58877e1` |

These are bounded checks on the identified images and fixtures. They
do not establish compatibility with every save, network service or device.
