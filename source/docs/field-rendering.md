# Field rendering in 1.3.6

Version 1.3.6 changes when terrain becomes ready, how the game
chooses a camera and where it draws a moving actor. It retains the field
art, models, palettes, animation resources, scripts, object placements
and Safari Zone messages of the [1.3.5 inputs](../distribution/game-1.3.5.json).
The best way to see the effect is to watch the edges of a moving view,
the space around an object at a doorway or the path of a follower on
the way to the water. A stationary frame can be identical to 1.3.5.
There is no increase in display resolution or model detail.

## Scope of the patch

The [builder](../sgp131/release_136.py) authenticates each whole input
and checks exactly thirteen disjoint intervals. It compares all bytes
between edits. Each overlay has both a compressed representation on
disk and an executable representation in memory.

| Intervals | Purpose | Locations |
|---:|---|---|
| 4 | Identify the version | Title tiles, Continue heading, Options version and its member CRC |
| 6 | Load the field, select poses and adjust Surf and indoor views | Overlay 1, three ARM9 regions, file end and overlay size |
| 2 | Adjust Fly and field move cut-ins | Overlay 2 and its ARM9 helpers |
| 1 | Open Options and the Guide with the final overlay table | Module descriptor in ARM9 |

Across the 513 files in the cartridge file table, only overlays 1 and 2,
the title archive at `a/0/4/6` and the Options archive at `a/0/3/8`
can differ. Check the other 509 files against the same language of
1.3.5, including file 156 in full. Compare the file table itself too.
Only the end of file 1 moves. The title and Options edits stay within
the space already assigned to their version displays.

## Poses in a crowd

The pose routine in overlay 1 reads a sprite ID at `0x021F8E82`.
Its next call selects a byte that the caller compares with 10.
For sprite IDs 519 and 520 the same selection used to scan 305 or
306 records, including the matching one, each time an object needed
its pose. With 14 Shellder and four Cloyster present, the repeated
search cost more than it did on the same road after the event.

The [Thumb helper](../features/overworld/pose.S) subtracts 519 into
a scratch register and compares the unsigned difference with 1.
Only those two IDs return zero immediately. All others reach the
unchanged category routine at `0x021FA298` with the full ID in r0.
This includes the [special consultant](../sgp13/consultant.py) at
ID 194. The change applies at the pose call alone, wherever the
two sprites appear. Initial model creation, movement scripts and
other callers retain their old lookups.

Before assembling an image, the [installer](../sgp131/field_transition.py)
checks the exact six-byte records at `0x022074A8`, uniqueness, terminal
ID, row indices 304 and 305, category 19 and the byte at offset 2
in the corresponding eight-byte record. It also checks the previous
Plus redirect to [training_sprite_category](../features/training-native/runtime.c)
at `0x021FA248`. That function now returns at `0x021FA24E`. This leaves
room for the 16-byte helper at `0x021FA250` in the old scan. The
assembly gap used to resolve the fallback branch stays out of the game.
Another layout needs its own checks before reusing this space.

To compare movement, record the approach from Route 15 and the same
walk after the crowd disperses. Track the number of active actors,
frame intervals, input masks, changes in tile position and the RNG
sequence. Repeat timed turns by releasing the direction at the same
tile. An update that finishes before VBlank can sample the release
on a different step. The game increments its counter at `0x021D1138`
both for the conditional wait at `0x02000DFE` and the regular wait at
`0x02000E1E`. Use the emulator's VBlank index as the time base and count
visits to the main loop at `0x02000DAC` separately. See the
[Fuchsia measurements](validation/candidate-1.3.6.md#fuchsia-city).

## Camera, movement and loading

The field draws from a sliding four-cell neighborhood. A piece of terrain
can become visible before its model is ready even when game updates
arrive at regular intervals.
Each cell covers 32 × 32 tiles. [Overlay 1](../sgp131/field_transition.py)
keeps the original four slots. On entry the [window code](../features/overworld/window.S)
selects the same neighbors as 1.3.5. Both local X and local Z split at
16. During movement the game previews the next tile and then commits
the position after shifting the slots. Only a northbound crossing
starts a new load early.

| Step within a cell | Which side of the window to load |
|---|---|
| North from Z 18 to 17 | North, two tiles earlier than in 1.3.5 |
| South from Z 15 to 16 | South, at the original boundary |
| Between Z 16 and 17, including a reversal | Keep the current pair of rows |
| East or west | Keep the resident rows and the original X split |

The preview uses the previous quadrant at offset `0xAD` in the
loader. The completed step recovers the resident row from the updated
slot at `0xAC`. This prevents a second swap when the player turns
inside the two-row band. A stationary lookup uses the original split.
Applying a fixed split at 18 to every lookup also changed which cells
loaded on a doorway exit. That earlier approach failed the
[Blackthorn City checks](validation/candidate-1.3.6.md#blackthorn-city-exits).

[The asynchronous tasks](../features/overworld/collision.S) take the
direction from the **request** at slot offset `0x2C`. The model task
points to slot + 16 and the collision task to slot + 20. A change of
player facing cannot switch an unfinished task to a different reader.
Each initial model read still takes at most 8,192 bytes. The last read
still returns. The implementation uses the following schedule.

| Step | Northbound request (4) | Other requests |
|---|---|---|
| Subsequent model reads | Up to 10,752 bytes each | Up to 8,192 bytes each |
| Texture binding and model initialization | Same dispatch | Separate dispatches |
| Collision header | One 16-byte read | Original seven reads |
| Collision arrays | One contiguous read | Original six reads |

The remaining byte count caps each request. Model cleanup releases
the counter that gates the collision task in a later dispatch. For a
northbound load the BDHC header occupies the first half of a 32-byte
stack frame including saved registers. The reader widens its six counts
to 32 bits and calls the existing buffer setup. The body spans the first
point through the last 16-bit index. The file contents, array positions,
collision rules and synchronous reader are unchanged.

For northbound BDHC files **under 1,024 bytes including the header**,
the task reads the body and publishes the ready flag in the same
dispatch as the header. At 1,024 bytes and above, the three stages run
separately. A short job can no longer be cancelled between header and
body. Check reversals for stale cells and repeated releases. The Thumb
return addresses for the new reads are `0x023D5D9D` and `0x023D5DE7`.
Compare requested and returned lengths. Count screen advances and blank
edges separately from host frame times.

[The field helpers](../features/overworld/surf.S) choose camera preset 4
in the Goldenrod Department Store basement and Tunnel warehouse (200, 202)
and preset 0 on floors 3 and 4 of the Olivine Lighthouse (222, 223).
They apply only when the stored preset is 11. The orthographic view in
the basements trades some vertical coverage for more room at the sides
near the player. The change occurs when creating the camera. The getter
used by warps and the stored byte at offset 106 in LocalFieldData are unchanged.
Check the stored byte **and** the live camera through a door, after Continue
and after returning. An item can be missing because of event state,
clipping or occlusion. A control without the item distinguishes its pixels
from the background. Count visible pixels and check that the player can reach it.

### Surf and the following Pokémon

[Surf](../features/overworld/surf.S) uses the current follower only
when the game selected it for the move. Check that the follower is
visible and adjacent and that the trainer still faces the selected
direction. A follower behind the trainer tries west then east when
facing north or south, or north then south when facing east or west.
Each attempt checks both dry tiles and the water corner. A follower
already at the side keeps that side and checks the corner. If the
checks fail the game uses its existing recall.

On success the child task stores the chosen side as 4 through 7 in
its cleared scratch word at offset 16. The draw hook requires the same
child, Surf parent, object ID and follower pointer. A different party
member can use Surf without moving this follower along the new path.
Rock Climb shares the child function but has a different parent and
never takes this branch.

[The path routine](../features/overworld/passage.S) reads the native
step, pause and jump. It writes only the temporary XYZ vector for that
draw. It leaves the position used by scripts, the movement speed,
collision checks and the water destination alone. There is no new timer.
The wait counter lets the follower keep moving around the trainer
while the logical position stays fixed. The previous distance-only
calculation closed the curve halfway through the jump.

Each of the two tables has 36 rows of four bytes. A model unit is
4,096 position units, or one sixteenth of a tile. The first two bytes
are the signed forward distance and unsigned side distance. The last
two are signed heights relative to the trainer. For travel east or
west, choose the height by the side of the detour. For travel north
or south, choose by the direction of travel.

| Phase | Rows | Source |
|---|---:|---|
| Walk | 0–16 | Distance along the approach, one unit per update |
| Wait | 16–27 | The existing child task counter, 0 through 11 |
| Jump | 27–35 | Distance ahead, two units per update |

A follower starting beside the trainer eases outward on that side.
The first and last positions use the original vector. Near the front
of a horizontal turn the X target uses the trainer's center to limit
the reach of the pose offset. The lower horizontal route limits its
height to at least −8 units. Lower values let the shore hide the
follower's feet when a rock blocks the other side.

Reuse these tables only with the same task layout, facing values,
movement distances and projection. Test both sides, a blocked shoulder,
a blocked water corner, both sides blocked, a different party member,
refusal, dismount and the follower's first steps afterward. The tables
do not inspect the sprite's outline. Large followers, a different
camera or a change in elevation can affect clearance. In the vertical
approaches the original figures can already overlap at rest and meet
again as the follower reaches the water. Check the middle of the
passage and both endpoints separately. Use the actual opaque pixels
of each pose. A projected sprite can repeat a row or column. Check
for missing pixels against the background as well as actor overlap.

### Fly and move cut-ins

[Fly and cut-ins](../features/overworld/landing.S) sample the active pitch
and perspective. At pitch −7230 and perspective 1857 the landing helper
adds a second copy of the absolute hop offset to the temporary position.
The cut-in shifts the trainer up eight units in its display coordinate
system. Neither changes the player’s tile, velocity or input. Compare a
feature on the hat and the point where the feet meet the ground before
and after control returns. Compare colors on matching opaque pixels.
Record the last frame on the 2D object layer and the first on the
3D field separately. In the [noon test](validation/candidate-1.3.6.md#fly-on-the-italian-games),
the foot stays at row 90 across the handoff. The small change in
brightness between layers remains, just as in 1.3.5.

### Resident code and rollback

The [reservation table](arm9-reserve-reservations.md#field-code-in-136)
describes the 1.3.6 allocation within the retired Guide. Address ranges
are half-open. The installer checks the entire 1,344-byte tail for zeros
on the 1.3.5 input. It preserves the adjacent trainer code at
`0x023D6000`. All four routines fit in the loaded image.
The installer adds no autoload record, heap allocation or save field.

Within ARM9, the installer authenticates the 500-byte helper, then
replaces a two-byte load at `0x023D5F76` with a Thumb branch to
`0x023D5AC0`. The branch executes only after the follower checks.
The new routine returns to the register and flag restoration at
`0x023D5FB8`. Its 268 bytes of instructions and literals plus 288
bytes of tables leave 20 bytes before the Fly helper. Restoring the
load and the original 556 zero bytes reverses just the path change.
The 100-byte Fly helper ends at `0x023D5D64`. The 156-byte task code
uses the entire space between that address and `0x023D5E00`. Restore
its zero preimage **and** the corresponding overlay before execution.
The remaining padding is split into 20 bytes before Fly and 12 bytes
after the resident camera and Surf code.

Offsets in this table are relative to the **decompressed** overlay.
Destinations are instruction addresses. Thumb symbol values have bit 0 set.

| Overlay | Site | Offset | Operation |
|---|---|---|---|
| 1 | `0x021E65A6` | `0x0CA6` | Camera selection → `0x023D5FD0` |
| 1 | `0x021F2206` | `0xC906` | Surf task → `0x023D5E00` |
| 1 | `0x021F5F64` | `0x10664` | Commit, initial placement and preview, 84 bytes |
| 1 | `0x021F6136` | `0x10836` | Initial placement → `0x021F5F72` |
| 1 | `0x021F6172` | `0x10872` | Preview next step → `0x021F5FA0` |
| 1 | `0x021F6328` | `0x10A28` | Quadrant and resident row selection, 52 bytes |
| 1 | `0x021F6686` | `0x10D86` | Later read size → `0x023D5D64` |
| 1 | `0x021F66D0` | `0x10DD0` | Dispatch after binding → `0x023D5D76` |
| 1 | `0x021F8E86` | `0x13586` | Pose selection → `0x021FA250` |
| 1 | `0x021F93FE` | `0x13AFE` | Temporary draw vector → `0x023D5F36` |
| 1 | `0x021FA250` | `0x14950` | Sprite category helper, 16 bytes, fallback → `0x021FA298` |
| 1 | `0x021FB1B2` | `0x158B2` | Asynchronous collision header → `0x023D5D84` |
| 1 | `0x021FB1CA` | `0x158CA` | Continue after buffer setup → `0x023D5DAC` |
| 1 | `0x021FB1CE` | `0x158CE` | Collision body → `0x023D5DC4` |
| 2 | `0x0224961C`, `0x02249A20` | `0x3A9C`, `0x3EA0` | Field move cut-ins → `0x023D5D36` |
| 2 | `0x0224B3D8` | `0x5858` | Fly landing → `0x023D5D20` |

Overlay 1 loads at `0x021E5900` (148,064 bytes). Its compressed size goes
from 109,672 to 109,728 bytes. It consumes 56 of the 408 verified padding
bytes, leaving 352. Both the FAT end and the low size bits in the ARM9 overlay
table change. Overlay 2 loads at `0x02245B80` (58,016 bytes) and remains
42,700 bytes compressed. Each stream has to round-trip through two BLZ
readers. Reject an unknown instruction, an occupied slot or a stale digest.

### Keep Options and Guide working

The two menus share a loader for overlay 54. Before opening either menu,
[the loader](../features/ui-native/module.c) checks the CRC32 of **all**
129 ARM9 overlay records. A size change to overlay 1 therefore affects
both menus even when overlay 54 and the menu assets are byte-identical.
The [module configuration](../features/ui-native/module.h) starts at
`0x023D7B60`. Word 17 at `0x023D7BA4` covers the entire 4,128-byte
table. The separate CRC at `0x023D7BE8` covers the Options text and
graphics member, including the version label.

The [composer](../sgp131/release_136.py) derives the table CRC after
collecting all edits. It rejects a stale input, a write crossing the
table boundary or a competing write to the derived word. It rereads
the module, Options and Guide descriptors from both images. It checks the
overlay 54 entry points, compressed and decoded payloads, FAT bounds,
localized resource sizes and checksums, font widths and available heap.
The loader needs separate ranges for the overlay and its table. The
[bridge](../features/ui-native/bridge.c) sets the role and generation
each time it opens a menu. Both fields start at zero on disk.
During play, open Options, exit, reopen it, then do the same for the Guide
list and an entry. Verify the actual pages on both visits. Returning to
the field after a fade can mean the loader rejected the module.

For reversal, compute all thirteen edits on the same untouched input.
Use `release_136.edits`, which calls `release_136.finalize` once,
then use `menu_patch.apply` and `menu_patch.readback`. Call
`release_136.check_menus` on the resulting image. For every edited
range, retain the input slice of the same length. Applying those slices
in the same order must restore the entire input, including FAT and
overlay records. For a play test, use a copy of the raw save and a
separate game file. To return to the previous version, reopen the original
game with its untouched save. Never copy a test export over the player's save.

## Measure the whole frame

Start with the same game language, cold boot, save copy, RTC, settings,
renderer and inputs. Count every VBlank including duplicates. Start at the
Route 34 Day Care, exit, go left to the shore and ride north past the station.
Repeat heading south from northern Goldenrod and from the Suicune end of
Cianwood. Reverse twice near the seam. Also approach from the side.
Run the following commands at the repository root with the
[build environment](../README.md#prepare) active.

```sh
export PYTHONPATH=source:source/distribution
python -m sgp131.field_review images before.png after.png
python -m sgp131.field_review traces before.csv after.csv
python -m unittest sgp131.test_field_review sgp131.test_field_landing \
  sgp131.test_field_transition sgp131.test_release_136
```

Use one 256×192 top screen or a 256×384 pair at native size. The tool
compares the upper screen and reports the changed rectangle, count and
near-black transitions (all RGB channels at most 8). Shadows and text can
also cross this threshold. Review the images, including both lower corners.
Compare the lower display separately if testing UI. The CSV needs one row
per VBlank with these headings, in any order.

```text
frame,scene_map,scene_x,scene_z,main_loop_jumps,active_objects,keymask,render_polygons,geometry_vertices
```

Use a monotonically increasing count of visits to the game loop for
`main_loop_jumps`. The output lists complete intervals only and reports
multiple increments, unmatched rows and geometry peaks separately.
[The review module](../sgp131/field_review.py) also provides two estimates.
`vertical` projects a target offset using a common length unit, DS angles
and the half field of view. Confirm the result on a capture. `overlap`
samples two sets of convex faces at 8×8 centers per tile in XZ. Check visibility
with the actual camera in motion, preserving alpha, depth and the edges
of the view. A projected overlap cannot establish whether the player
can see the object. Measure heap, VRAM and CPU separately.
