# Challenge for 1.3.7

This stage adds a third preset to **EVs and IVs**. Default
keeps the normal rules. Custom keeps the independent choices for your
starter, future catches, EV gains and opposing Trainers.

The [release build](../first/) offers **Plus Options** before Professor
Oak's introduction and when continuing a save without Plus settings.
Select **EVs and IVs**, press **Right** twice from Default and press
**A** to apply the whole list. **B** discards all edits. To change
your choices later, open **Options** and go to **EVs and IVs** on
the third page. Save in game to keep your choices. Return to Custom
to see your previous settings.

| What changes | Challenge |
| --- | --- |
| Regular story battles | Your party, opposing Trainers, partners and wild Pokémon use six 31 IVs and zero EVs. |
| Your existing Pokémon | Their stored IVs and EVs still apply outside battle. They keep experience, level changes, damage, status, item changes and spent PP. |
| Your starter and future regular catches | Each receives six permanent 31 IVs. Leaving Challenge does not undo these acquisitions. |
| EV gains | Disabled. Resolve outstanding EV training at Day Care first. |
| TMs and HMs | Independent of the battle preset. |

The rules for granting permanent IVs do not include Eggs, trades or gifts.
Once hatched, traded or received, those Pokémon still use the temporary
stats in supported battles. Temporary stat changes can affect Hidden
Power. Only permanent IV changes carry over to breeding. HP converts
between the two stat scales and can round when a Pokémon takes damage
or heals.

Roaming encounters, the Safari Zone, Bug-Catching Contest, Pal Park,
tutorials, link battles, recordings and special facilities are outside
the temporary battle rule. The separate EV and capture rules can still
apply. In particular, a catch made through the regular capture routine
can receive perfect IVs even if the battle used the original stats.
See the
[validation notes](../../../docs/validation/candidate-1.3.7.md#challenge-test-build)
for the difference between in-game checks and synthetic tests.

## Build and verification

The [1.3.7 release build](../../../docs/update-workflow.md#build-and-stage-137)
already includes Challenge. The standalone commands below stop before
the [Options stage](../options_hg/). They reproduce an intermediate game
with the earlier Options interface. In that intermediate build, press
**X** after Professor Oak's introduction to open **Rules**. Keep these
test patches separate from the release.

To isolate the stage, use the same toolchain, `PREVIOUS` and `CHARMAP`
as in the release build. Set `BASE137` to an unused directory path and
`new_it` to a new file. The base must match the
[intermediate manifest](../../../distribution/intermediate-1.3.7.json).
Run from the repository root.

```sh
PYTHONPATH=source python3 -B -m sgp131.release_137 build "$PREVIOUS" "$BASE137" --charmap "$CHARMAP" --base-only
base_it="$BASE137/IT.nds"
charmap="$CHARMAP"
PYTHONPATH=source python3 -B -m sgp131.rules137.challenge IT "$base_it" "$charmap" --output "$new_it"
PYTHONPATH=source python3 -B -m unittest discover -s source/sgp131/rules137/challenge -t source
```

Omit `--output` to verify in memory. An existing output is rejected. The
builder checks all edited ranges, the overlay table, the two decoders,
the three language labels, the native fonts and the exact output digest.
It also reverses every edit in memory and compares the full result with
the base. The standalone command leaves the release images and updater unchanged.

### Check the ARM9 battle hooks with C++17

Add `--battle-cxx17` to the build or patch command. The default compiler
mode is C11. The optional [C++ entry point](battle.cpp) compiles the same
[battle logic](battle.c) with C linkage and checks the ARM9 memory layout.
The [linker](native.py) uses the C++17 result only when both Thumb modules
and all three entry addresses match the reference C11 build exactly.
The C++ compiler disables exceptions, RTTI and thread-safe local statics.

The option covers battle setup, stat recalculation and the return to
the original party. It leaves the game clock and emulator renderer alone.

### Make a patch for an original game or a previous version

The builder needs two images. The first is the unmodified 1.3.7 base in the
target language. The second is the image that the player will patch.
Install Git, Node.js and xdelta3 on your PATH. Set `ROMPATCHER` to the root of
the RomPatcher.js checkout at the revision in the
[1.3.7 package contract](../../../distribution/release-1.3.7.json).

For a fresh installation in any of the five languages, the patch source
is **HeartGold USA Rev. 0** (134,217,728 bytes, SHA-256
`65f02a56842b75aa92d775d56d657a56fe3fa993550b04dc20704ab82d760105`).
For example, to prepare the Italian patch, run

```sh
PYTHONPATH=source python3 -B -m sgp131.rules137.challenge IT "$base_it" "$charmap" \
  --patch-from-usa "$USA" --rompatcher "$ROMPATCHER" \
  --output "$test_dir/USA-to-Challenge-IT.xdelta"
```

### Experimental ARM9 camera selector

The separate [camera build](camera_cxx17.py) compiles the battle modules and
[field camera selector](camera.cpp) as freestanding C++17 for ARM946E-S.
The selector chooses a camera index from the map header or the existing
Plus exception table. It preserves the original choice for each map.
Use the development base and the unmodified USA source described above.

```sh
PYTHONPATH=source python3 -B -m sgp131.rules137.challenge.camera_cxx17 \
  IT "$base_it" "$charmap" --patch-from-usa "$USA" \
  --rompatcher "$ROMPATCHER" --output "$test_dir/USA-to-camera-IT.xdelta"
```

The command accepts EN, IT, FR, ES and DE. It checks the complete E2
image in memory, the 84-byte selector, its five literals and the Thumb
entry point. After replacing the selector, it verifies the new image
hash and reverses the edit in memory. Two independent decoders must
reconstruct the same image before a new patch can be written.

Each patch applies directly to USA Rev. 0. Keep it separate from the
standard Challenge patches. The resulting image has a different hash
and falls outside the E2-only emulator profile. This experiment leaves
the rendering rate, aspect ratio and game clock unchanged.

### Update a previous installation

For an update from [1.3.6](../../../distribution/game-1.3.6.json), the patch
source must match the target language.

```sh
PYTHONPATH=source python3 -B -m sgp131.rules137.challenge IT "$base_it" "$charmap" \
  --patch-from-136 "$previous_it" --rompatcher "$ROMPATCHER" \
  --output "$test_dir/1.3.6-IT-to-Challenge.xdelta"
```

Use an existing output directory on a volume that supports hard links.
The filename must be new. Before
writing the patch, the builder applies it with xdelta3 and RomPatcher.js
and checks both results against the expected size and SHA-256. It prints
the patch digest followed by the game digest. Temporary images are removed
on exit. Apply just one patch to a copy of the exact source chosen above.
The two routes produce the same game in the selected language. The patches
contain game changes only. They leave the emulator and BIOS untouched.

## State and limits

The existing rule word gains a distinct tag. Its low seven bits retain the
previous settings. Unknown tags stay unsupported. No extra record is added
to a Pokémon or the save. Battle setup retains the original party. Only
the battle system's working copies receive the temporary stats. Each
party slot has its own HP reference. Level-up restores real units before
calling the native stat calculation and then updates the reference.
A fainted Pokémon remains fainted. A newly appended catch is outside the
prefix of slots restored at the end of battle.

This relies on the native slot order and checks personality, species and
Trainer ID before restoring each slot. A mismatch suppresses the copy of
that party, including any rewards. This requires a single battle system
and all four native copy-back calls in order. Overlapping systems and
arbitrary party rewrites during battle are unsupported. Keep a backup
of any save used for testing.
