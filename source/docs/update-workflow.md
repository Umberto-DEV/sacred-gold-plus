# Repeatable update and localization procedure

Use this page for 1.3.2 and later updates. Historical reports retain their original
candidate identities; add new evidence rather than relabelling an older test.
Proprietary inputs and private validation evidence remain outside the public
source tree.

Start from the [latest published release](https://github.com/Umberto-DEV/sacred-gold-plus/releases/latest)
and read the game and package contracts for that exact tag.
For 1.3.7, see [Build and stage 1.3.7](#build-and-stage-137),
the [game manifest](../distribution/game-1.3.7.json),
the [package contract](../distribution/release-1.3.7.json) and the
[validation report](validation/candidate-1.3.7.md).
For 1.3.6, see [Build and stage 1.3.6](#build-and-stage-136),
the [game manifest](../distribution/game-1.3.6.json) and the
[validation report](validation/candidate-1.3.6.md).

For 1.3.5 the [game manifest](../distribution/game-1.3.5.json),
[package contract](../distribution/release-1.3.5.json) and
[validation report](validation/candidate-1.3.5.md) cover five primary
patches from HeartGold USA (Rev. 0) and 225 direct updates from earlier Plus
images. The ZIP lists all 230 routes, including the five primaries.

The historical 1.3.4
[game identities](../distribution/game-1.3.4.json), [package contract](../distribution/release-1.3.4.json)
and [acceptance report](../../BUG-FIXES-1.3.4.md) describe five game targets and
225 direct updates from 45 recognized inputs. The previous
[1.3.3 package contract](../distribution/release-1.3.3.json) selects five
targets, 40 recognized sources and 200 direct updater routes in one ZIP, with
five primary clean-ROM patches, ten localized PDFs, eight shared English
guides, 15 cheat files and four preserved builder inputs. The original 35 source
IDs retain their hashes; five distinct IDs cover corrected 1.3.2 installations.
Unknown hashes and missing routes fail admission. Older targets are source
inputs, not additional destination versions. See the
[correction and acceptance report](validation/fixes-1.3.3.md).

The [r4 package contract](../distribution/release-1.3.2-r4.json),
[documentation-only contract](../distribution/documentation-1.3.2.json) and
[editable workspace](../../package/README.md) retain the historical 1.3.2
identities and document-only workflow. Preserve their frozen hashes and reports.

| Change or evidence | Read and update |
| --- | --- |
| Player features and supported languages | root `README.md`, `CHANGELOG.md`, current change register |
| Locale ownership, original inputs and native presentation | `localization.md`, `localization/languages.json`, `localization/locales/<locale>/` |
| Menu, help and contextual Guide screens | [HGSS interface contract](hgss-ui-contract.md), including entry points outside the field menu |
| Shared core, compiler/input pins and activation | `source/README.md`, `sgp131/README.md`, actual workbench receipts |
| Save layout, migration and preserved fields | repository save requirements, event-bank/Plus/Bag owner sources, existing raw-save comparisons |
| Exact candidate acceptance | a new dated/versioned report under `docs/validation/`; [physical test method](native-hardware-validation.md) |
| Player PDFs and notices | each locale's `documents.json` for installation/news; `guides/catalogue.json`, `distribution/package_workspace.py`, original guide helpers and the clean-retail baseline |
| Cheat compatibility | each locale's `cheats.json`; `localization/cheats.py`, exact target identity and native preimages |
| Source routes and package identity | game/package contracts under `distribution/`; documentation-only identity in `documentation-1.3.2.json`; `distribution/README.md` |
| Player release page | [Release template](../distribution/RELEASE-NOTES-TEMPLATE.md) and [version-specific highlights](../distribution/prepare_release.py). From 1.3.7 the entire maintenance line is `Bug fixes`. |
| Public admission and CI | `.github/public-files.json`, `.github/check_public.py`, `source/run_tests.py` |

## Minimal release gates

1. Authenticate originals and historical sources by complete SHA-256 and size.
   Preserve original ROM/save inputs. Add a new recognized source explicitly;
   never infer compatibility from filenames, header language or version text.
2. Build one current target per language with the guarded tools. Keep source
   ownership explicit. Check translated-key coverage, command arguments, glyphs,
   context-specific text geometry, resource budgets and independent byte readback.
   Regional presentation must preserve unowned gameplay bytes and save structures.
   Freeze shared code, locale copy, generated C descriptors and explicit source
   pins together before building EN/IT cores and regional presentations. Record
   exact UI/mechanics configurations; changing them creates a new candidate.
   Ordinary field text, button-cap footers and confirmation action bars have
   different native geometry; check each context rather than one global limit.
3. Reuse the established bounded runtime scripts: cold first boot/New Game,
   completed Mom conversation and player movement. Use raw-save copies for
   Continue → native SAVE → process exit → cold Continue. Compare protected
   progress, Pokémon, inventory/Bag extensions and existing Plus settings.
   Record exact hashes, actual captures and limitations. No full-playthrough
   claim follows from this gate. Savestates do not replace raw saves. Check the
   affected localized UI with visible captures. Any inherited result needs an
   explicit byte-lineage explanation and separately identified successor checks;
   never relabel a predecessor's capture.
4. Cover save-format categories with representative existing fixtures, including
   saves without Plus data and saves with populated extensions/settings. Reuse
   owner/component regressions for migrations. A ROM-only patch never edits a
   `.sav`; every recognized source route must reconstruct the same complete
   target bytes for its chosen language.
5. Generate translated manuals from the final target and the clean baseline
   selected by `primary_sources(version)`. From 1.3.5 every locale uses USA. Verify numerical parity between languages and inspect representative
   rendered pages. Authenticate every PDF and cheat file by size/hash in the new
   contract. Recheck installation hashes whenever a target changes.
   Current delivery has ten localized installation/news PDFs and eight shared
   English gameplay guides, plus each language's revision-bound cheat files.
   Use the explicit package contract for the release under test; the seeded package workspace
   retains the historical 1.3.2 document-only recomposition workflow.
   Historical renderers remain reproducible. Regenerate target-bound material
   after a target-hash change, updating the corresponding document authorities.
   Admit cheat instructions only after complete target/native preimage checks;
   unresolved runtime pointers stay omitted with localized explanations.
6. Review the diff; explicitly admit new public files, run `git diff --check`,
   the public-file checker and relevant code tests. Inspect the entire outgoing
   history against `origin/main` for private artifacts before pushing. Wait for
   hosted CI, which does not build or accept commercial ROMs.
7. Require every recognized source ID from the applicable package contract
   exactly once in each target's route list. Encode all routes and decode each
   with both xdelta3 and the pinned independent Rom Patcher JS implementation.
   Check complete target hashes, ZIP members, per-language documents, manifests
   and checksums. Verify the single ZIP against its applicable authority: the
   1.3.3 package, frozen r4 baseline and historical documentation-only delivery
   are different archive identities. The [workspace procedure](../../package/README.md)
   verifies document changes while protecting the non-document members,
   including the existing patches, cheats, updaters and developer inputs.
   A package-only successor pins the accepted game identities; a changed game
   needs its own candidate acceptance. Publication is a separate authorized step:
   use a fresh version for corrections. Retire older public releases and their
   tags according to the two-version procedure below.

The [Guide correction report](validation/guide-opening-1.3.2.md) separates
bounded host/native-save results from the reported Android UI check. Nintendo
hardware tests use the [native-hardware procedure](native-hardware-validation.md)
and are a separate evidence class, not implied by those results or green CI.
Preparing or publishing a package does not install it on a device.

Universal routing means all explicitly recognized bases, not arbitrary damaged
or modified ROMs. Unknown inputs fail admission. Choose the destination language
explicitly; ordinary updates retain the existing language, variant, filename,
path, emulator association and current personal save. Installation on a device
also requires the current backup and exact-successor procedure in repository
instructions; preparing/publishing an update does not install it.

## Update an existing installation in place

Use this checklist for a game-only upgrade. Keep one installed copy of the
chosen language and edition. Leave the emulator, frontend, controller layout
and other games alone.

1. Finish the current session with the game's **SAVE** command and exit the
   emulator. Stop if a game is running, a newer savestate may contain unsaved
   progress, or the active save is unclear. Read the emulator's SRAM setting
   and confirm the library entry and launcher association. A matching filename
   alone cannot identify the active save.
2. Record the installed ROM path, size, full SHA-256, language, edition, game
   code and cheat checksum. Back up the ROM, raw `.sav`, savestates, relevant
   settings, metadata and available cheat catalog off the device. Verify the
   backups against fresh device reads. Keep personal files out of Git.
3. Use the update patch for that exact installed version and language on a
   working copy. A patch for the original retail game has a different input.
   Verify the full result against the intended build. The version label alone
   cannot distinguish candidates.
4. Record the global cheat switch, folders, custom codes and the enabled
   flag of **each** entry. Check the new game code and checksum, then compare
   conditions and write destinations in the relevant modules. Account for
   overlays that share addresses. Test the actual enabled set on copies.
   An unchanged database key cannot prove a gameplay effect. Stop on an
   unresolved conflict with an enabled code. Never use a global cheat import
   to update the game. It can reset existing selections.
5. In isolation, run **Continue → SAVE → exit → cold Continue** using the
   exact new ROM and a fresh copy of the active raw save. Check the new save
   bank, location, story progress, party, PC storage, inventory including
   expanded slots, and existing Plus settings. Account separately for expected
   clock or save-counter changes. Never send the test save back to the device.
6. With the emulator still closed, stage the verified ROM under a unique
   temporary name in the same directory, outside the launcher's recognized
   extensions. Recheck the device, free space, source ROM, save and staged
   hashes. Use a same-filesystem atomic replacement at the original path.
   Stop if that operation is unavailable. Sync and read back the whole ROM.
7. Verify the original raw save and savestates byte for byte. Check the
   library path, launcher binding, settings, catalog, global switch and all
   individual activations again. Confirm there is one game and no staging
   residue. Resume through **Continue** instead of loading an old savestate.

If verification fails, preserve any newer progress first. Test the previous
ROM with a separate copy of the current save through the same cold restart
check. Stop if that combination fails. Restore only the previous ROM from
its verified backup when the installed file still matches the failed upgrade.
Repeat the file and activation checks after rollback. Never overwrite new
progress with an earlier save or a test copy.

Record the exact input and output hashes and the checks that ran. Distinguish
an unchanged activation from a cheat effect actually observed in play.
Keep device identifiers, paths and individual save data in the private record.

## Native interface conventions

Use the corresponding HeartGold screen as the visual and interaction
reference for a new page. Check its layout at 256 × 192 on the relevant
LCD, the focus and disabled states, the first usable input, the transition
in both directions and the sounds on accepted actions. Use the existing
game resources through the game's own loaders. Keep those resources in the
player's ROM. Verify the actual functions and data for each target before
reusing them, since a patched overlay can replace a retail entry point.

For Options, align each label on the left and its value on the right.
Use the native row pitch, focus border and arrow wells across the sheets.
Move the sheet as a unit when it changes. Keep the title and version small.
Keep instructions out of the permanent layout. Left and Right change
values in place. A applies the draft to the current game. B leaves a clean
list immediately and asks about pending edits in the game's message frame
with a separate Yes/No box. Y opens contextual help in the selected frame.
Show the continuation arrow only when another page follows. A advances
or closes the text. Applying options and saving the game are separate
actions. Keep the existing persistence rules for each setting.

Check rapid taps, held directions, opposite inputs, page boundaries,
cancel and re-entry with the same save and route on each build. Compare
input to the first visible change and to the final stable image. Record
the game hash, language, timings and unit of measurement. Confirm every
language fits the actual font and frame, including the longest Custom
page, help and prompts. Check native sound calls separately from the
visual tests. Verify the Guide, save compatibility and active cheats
again whenever replacing the shared scene.

## From a code change to five verified game files

1. Reproduce the reported behavior against an exact published target. Save
   the input, expected result and a repeatable check. Identify the owner in the
   [source map](architecture/README.md). Edit the owning source, build recipe
   and relevant tests. Register new release tests in [the runner](../run_tests.py).
   Verify the failed case now passes and exercise adjacent unchanged paths.
2. Use a full clone with the published ancestor. Prepare the private retail
   inputs, authenticated developer inputs, toolchain and charmap described in
   the [build guide](../README.md#prepare). The [composition guide](../sgp131/README.md)
   gives the bootstrap, source compilation and workbench commands. EN and IT
   have their own cores. The [regional build](localization.md) composes FR, ES
   and DE presentation using the English core and the corresponding retail
   donors. A small successor can instead apply a bounded finishing stage to
   each authenticated predecessor. Use the stage that owns the actual change.
3. Keep the published builder reproducible. Add the successor recipe and its
   game manifest. The [1.3.4 finishing stage](../sgp131/release_134.py)
   demonstrates separate `build` and `verify` entry points. Its
   [working command lines](../../BUG-FIXES-1.3.4.md#reproduce-the-build-and-verification)
   accept exactly 1.3.3 as input and 1.3.4 as output. A later successor needs
   its own input/target pins, independently verified output and regression test.
4. For EN, IT, FR, ES and DE independently, record predecessor hash, successor
   SHA-256 and length, toolchain and target-specific evidence. Read the
   changed resources back from the final image. Run Continue, in-game SAVE
   and cold Continue on separate copies of old raw saves. Cover legacy and
   advanced Plus data, team, PC, inventory, expanded Bag and settings.
   Preserve original hashes and identify emulator, language, missing fixtures
   and any physical-device results separately.

### Build and stage 1.3.7

The [release builder](../sgp131/release_137.py) starts from the five
[published 1.3.6 games](../distribution/game-1.3.6.json). Use either the
[1.3.7 download and recovery files](../distribution/README.md#rebuild-from-the-137-download)
or the complete 1.3.6 ZIP as shown below. Both paths use the same
composition and verification commands.

Run from the repository root in the [build environment](../README.md#prepare).
Set `USA` to your unmodified HeartGold USA (Rev. 0) dump and `ZIP136` to the
[1.3.6 ZIP](https://github.com/Umberto-DEV/sacred-gold-plus/releases/download/1.3.6/Sacred-Gold-Plus-1.3.6.zip).
Use absolute paths. Set `PREVIOUS` and `CANDIDATE` to unused private paths
under an existing directory. Set `CHARMAP` to the pinned `charmap.txt`
with SHA-256 `58861d34f40623fd2a9b29c10a79ee2ec872182285a288381759a3b251412ded`.

```sh
export PYTHONPATH=source:source/distribution
python -m distribution.updater_history 1.3.7 \
  --usa "$USA" --previous-package "$ZIP136" --output "$PREVIOUS"
python -m sgp131.release_137 build "$PREVIOUS" "$CANDIDATE" --charmap "$CHARMAP"
python -m sgp131.release_137 verify "$PREVIOUS" "$CANDIDATE" --charmap "$CHARMAP"
export SGP_TM_136_ROM_DIR="$PREVIOUS" SGP_TM_137_ROM_DIR="$CANDIDATE"
python -m unittest sgp131.test_release_137 sgp131.test_reusable_tm
python -m unittest discover -s source/sgp131/rules137 -t source
```

The builder authenticates all five inputs before staging any outputs.
Each game goes through four stages.

1. The base changes the title, Continue screen, settings label and checksum.
   It also installs the [game rules](../sgp131/rules137/) and Route 47 fix.
2. The [Challenge builder](../sgp131/rules137/challenge/) checks the exact
   [intermediate manifest](../distribution/intermediate-1.3.7.json) and
   game before installing the third EV and IV preset.
3. The [Options builder](../sgp131/rules137/options_hg/) checks the Challenge
   image, adds the three-page interface, Guide controls and Box navigation,
   updates localized labels and enables automatic field character loading.
4. [First-time Plus setup](../sgp131/rules137/first/) checks the Options
   image and installs the same editor for New Game and for Continue
   without a Plus record. It preserves the native save layout.

`build` compares the complete outputs with the [game manifest](../distribution/game-1.3.7.json).
`verify` repeats the composition and compares every byte with the five
files in `CANDIDATE`. Check the hashes against the
[tested images](validation/candidate-1.3.7.md).
Use these final images for the TM tests, patches, screenshots and manuals.
Without `SGP_TM_136_ROM_DIR`, five ARM tests skip. Without `SGP_TM_137_ROM_DIR`,
the installed-image test skips. Require both sets for release checks.

The builder checks the three version labels on the final images. It verifies
the Thumb call at the end of TM teaching and checks the surrounding
code against the complete original routine. Validate the settings scene
and its callbacks, the expanded menus and all five language banks.
The two rule editors share variables `0x415C` and `0x415D`. Zero keeps
the 1.3.6 behavior. Never initialize these variables while loading an
existing save. An unrecognized value must survive unrelated edits.
[Walk speed](../sgp131/README.md#walk-speed-in-137) is a session setting.
Verify Normal, Hold R and Fast, cancellation and cold restart separately.
Compare the original avatar command and the physical step in all four
directions, including running shoes, stopping, doors and the follower.
Keep overlay 54 within both of its original limits and check the complete
4 KiB field module before and after the edit.

The builder also checks the Route 47 encounter and dialogue in script member 260
before and after the edit. Keep the 1.3.1 builder unchanged when reproducing
older versions. The [encounter tests](validation/candidate-1.3.7.md#route-47)
cover the bridge height, the two Grunts and Alakazam's interaction.

For development only, set `BASE137` to a separate, unused directory path.
To stop before Challenge, use the same switch on both commands.

```sh
python -m sgp131.release_137 build "$PREVIOUS" "$BASE137" --charmap "$CHARMAP" --base-only
python -m sgp131.release_137 verify "$PREVIOUS" "$BASE137" --charmap "$CHARMAP" --base-only
```

The [standalone Challenge command](../sgp131/rules137/challenge/README.md#build-and-verification)
consumes these intermediate files. Its own [output hashes](validation/candidate-1.3.7.md#challenge-test-build)
identify the next stage. All four stages display 1.3.7. Keep every
intermediate set and its test patches outside release staging.

To check the intermediate Options images in memory, use the restored
1.3.6 inputs and character map from above. Each call checks the image
before first-time setup against the Options builder's pinned SHA-256 and
prints its language, size and digest.

```sh
for lang in EN IT FR ES DE
do
  python -B -m sgp131.rules137.options_hg "$lang" "$PREVIOUS/$lang.nds" "$CHARMAP" || exit 1
done
```

The single-language Options command accepts `--patch-from-usa` for the
USA Rev. 0 dump or `--patch-from-136` for the matching 1.3.6 game. Supply
`--rompatcher` and a new `--output` file for either patch route. Each
route checks both decoders. Add `--battle-cxx17` to compare the linked
ARM9 battle modules and entry points with the C11 build.

In every language, start a new game and check that setup precedes
Professor Oak. Test **B** after edits, then **A** in a fresh run.
Check the help on the bottom screen and confirm that the welcome
appears on top with the Poké Ball below. Confirm that the original
tutorial follows without the three extra Plus pages. Choose a character
and name. Check the Guide from the field and the START entry in the
Summary on the stats page.
Check your choices again in the field, after SAVE and on a cold
Continue. Repeat both paths from a save without Plus settings.
This time there should be no welcome or naming screen. An existing valid Plus record must skip setup. A rejected
record must never be treated as an absent one.

For each change to these menus, compare both empty and occupied slots in
Move Pokémon. Measure the first detected direction, first visible cursor
movement, panel redraw and earliest accepted second direction separately.
Repeat an occupied-slot move. Check the original selection sound and
verify the final input state even when the wait starts and ends between
samples. Check both Box-name directions, the party boundary and leaving
and reopening the PC.
Compare the party, all stored records and raw save before and after a
browsing-only run. On a separate save copy, change the frame in Options,
check the live preview and help, save in the field and verify the frame
on a cold Continue. Test short repeated taps with different starting
frames. A picture taken at rest cannot show a missed tap or an extra wait.

Match the upper-right version on all three Options sheets to the version
in the build. Cross both page boundaries in both directions. Check that
the last sheet scrolls through every Custom and Pro row, that Shiny
follows TMs and HMs and that R stops on the third sheet.
Try each menu color, open the Guide and follow an article
link. Check the four equal rows, centered arrows, title and counter in
every language. Back out to the same entry. Test cancel and discard,
then apply a new color and frame together with A on the Options list.
Confirm both after saving and restarting. The message frame and menu
color are independent.
Match the article border to the same frame in Options. Read the initial
frame number from the game. Left from frame 1 selects 20 and Right from
20 selects 1. Check both canvases, a seven-line page and the alignment
of the list after returning. Compare the rendered border pixels when
checking alignment. The DS scroll registers are write-only.

For ARM9 development, the [separate camera experiment](../sgp131/rules137/challenge/README.md#experimental-arm9-camera-selector)
rebuilds the field selector in C++17 and checks a direct USA Rev. 0
patch against its own image and patch hashes. Keep these experimental
outputs outside staging and the updater.

For staging, keep all 51 previous sources and add the five published
1.3.6 games. The 280 routes include five primary patches from the USA
dump and 275 direct updates. Verify the four developer inputs and five
recovery deltas against the 1.3.6 download. Capture the Guide again on
the new game. Check all 18 PDFs and 15 cheat files against the target
hashes. The XML and MCH names omit the version. Each README identifies
the exact game and explains how to select a single nature.

### Build and stage 1.3.6

The [1.3.6 build](validation/candidate-1.3.6.md) uses all five
[1.3.5 inputs](../distribution/game-1.3.5.json). Set `USA` to a HeartGold
USA (Rev. 0) backup and `ZIP136` to the complete
[1.3.6 ZIP](https://github.com/Umberto-DEV/sacred-gold-plus/releases/download/1.3.6/Sacred-Gold-Plus-1.3.6.zip).
Check its size and SHA-256 against the
[1.3.6 delivery receipt](https://github.com/Umberto-DEV/sacred-gold-plus/blob/1.3.6/source/distribution/build-input-delivery.json).
Set `DELIVERY136` to a private copy of that JSON from the 1.3.6 tag.
The [recovery procedure](../distribution/README.md#rebuild-from-the-136-download)
explains how the five 1.3.5 inputs can be restored from these two files.
Use the [build environment](../README.md#prepare), Python 3.14.7 and Apple
clang 21.0.0 (clang-2100.5.3.3). Set `CHARMAP` to the verified table with
SHA-256 `58861d34f40623fd2a9b29c10a79ee2ec872182285a288381759a3b251412ded`.
Run from the root. Set `REFERENCES`, `PREVIOUS` and `CANDIDATE` to
separate private paths under an existing directory. The candidate path
must be unused on the first build.

```sh
export PYTHONPATH=source:source/distribution
python -m distribution.download_inputs --delivery "$DELIVERY136" \
  --container "$ZIP136" --destination "$REFERENCES"
python -m distribution.updater_history 1.3.6 \
  --usa "$USA" --previous-package "$ZIP136" --output "$PREVIOUS"
python -m sgp131.release_136 build "$PREVIOUS" "$CANDIDATE" --charmap "$CHARMAP"
python -m sgp131.release_136 verify "$PREVIOUS" "$CANDIDATE" --charmap "$CHARMAP"
```

[The builder](../sgp131/release_136.py) authenticates every input and
reassembles the resident hooks. It checks both field overlays,
the three version labels and the two menu checksums. The thirteen
allowed edits exclude field art, animation resources, text changes
outside the labels and placement data. Keep the whole message archive
at `a/0/2/7` unchanged, including the Safari Zone object list.
It compares the complete games with the
[game contract](../distribution/game-1.3.6.json). Verification repeats the
composition and checks every output byte. The [field guide](field-rendering.md)
explains the loading sequence, camera checks, memory reservations and
movement tests. Include the [menu loader checks](field-rendering.md#keep-options-and-guide-working)
whenever any compressed overlay changes size. The version label alone
cannot show that the menus open.

To reproduce the code checks, set `RESULTS` to a new
private JSON path and run the test command below. Some historical tests
require additional fixtures. Inspect executed methods and skip events
separately.

```sh
python source/run_tests.py --richiedi-compilatore --jobs 2 --json "$RESULTS"
```

For each target use separate copies of old raw saves. Include an advanced
save already written by 1.3.5. Check the three [version displays](#where-the-version-appears),
Continue, a native save, full exit and a fresh Continue. Check the
selected save bank, progress, team, PC, expanded Bag and Plus settings.
Record the same save bytes after cold Continue and again after browsing
the menus. Inspect the field and the reopened pages at native size.

Use the two complete screens from that last run for Options in English
and Italian, the English Guide list and the Italian Guide entry. Exclude
private information. Check reopening, PNG hashes, the target digest for
each language and the renderer identity. Preserve earlier entries under
`historical_inputs` in the [gallery index](../../images/captures.json),
including when a fresh capture is byte-identical.

For staging, set `INPUTS` to a private JSON mapping with absolute paths.
Include `clean-us`, `published-package` pointing to `ZIP136`, the five
`plus-1.3.5-<lowercase locale>` inputs and the five
`target-<uppercase locale>` outputs. This twelve-entry map reproduces
the package with the [published-patch checks](../distribution/README.md#rebuild-from-the-136-download).
The initial staging run instead used the complete sources available
at the time and `previous-package` pointing to a saved 1.3.5 ZIP.
The [composition procedure](../distribution/README.md#135-single-download)
explains the two projections and their limits.

Use the four verified developer files under `REFERENCES`, the pinned
Rom Patcher JS checkout under `ROMPATCHER` and an unused private directory
for `STAGE`. Set `GUIDE_SHA256` to the reviewed 1.3.6 digest of
`images/guide-EN.png`. A stale screenshot or mismatched hash must stop
preparation.

```sh
python -m distribution.prepare_release 1.3.6 --inputs "$INPUTS" \
  --references "$REFERENCES" --rompatcher "$ROMPATCHER" --charmap "$CHARMAP" \
  --guide-image images/guide-EN.png --guide-sha256 "$GUIDE_SHA256" \
  --location-notes source/distribution/documentation-1.3.2.json --output "$STAGE"
```

The expected matrix is 51 sources × 5 targets. The 255 routes include
the five USA primary patches and 250 direct updates from earlier Plus
editions. Match the staging report to the game manifest and check both
decoders, the exact list of composed inputs, 18 PDFs, 15 cheat files
and the reopened ZIP. Review the rendered pages separately. Keep the
stage private and preserve the original downloads, contracts and manuals.

### Build and stage 1.3.5

For a first build, set `USA` to an unmodified HeartGold USA (Rev. 0)
backup (134,217,728 bytes, SHA-256
`65f02a56842b75aa92d775d56d657a56fe3fa993550b04dc20704ab82d760105`).
This historical recipe requires a saved copy of the old package.
Set `PREVIOUS_ZIP` to the 1.3.4 ZIP identified by its
[original receipt](https://github.com/Umberto-DEV/sacred-gold-plus/blob/4fa4a58ce7d96c0827ba7160f8e9608b2dda04eb/source/distribution/build-input-delivery.json)
and `PREVIOUS` to a private directory. The command below checks the archive
and restores each missing language. Existing files must match their pins.

```sh
PYTHONPATH=source:source/distribution python -m distribution.updater_history 1.3.5 \
  --usa "$USA" --previous-package "$PREVIOUS_ZIP" --output "$PREVIOUS"
```

The build starts with the five [published 1.3.4 images](../distribution/game-1.3.4.json)
named `EN.nds`, `IT.nds`, `FR.nds`, `ES.nds` and `DE.nds` in one private
directory. Use the Python environment described in the [build guide](../README.md).
The [successor](../sgp131/update.py) uses the pinned Python 3.14.7 toolchain and
Apple clang 21.0.0 (clang-2100.5.3.3) to compile the resident components and
overlays. A hash mismatch stops the build. Use fresh output directories.

The [field installer](../sgp131/overworld.py) checks the three archive readers,
eight named archives and the open-handle paths. It also checks the Training
and Shiny code, stack layout via exact caller identity and unused code space.
The read-only check for erased Training sectors reads 256 bytes at a time
into the existing 452-byte buffer. The chunk containing the previously
checked 32-byte marker reads only the other 224 bytes. Exercise failed reads,
occupied sectors and the original write path whenever this code changes.

The Guide button shares the original seven-icon menu. Check the ARM9
dispatcher, the 3,072-byte resident slot and the six callbacks in overlay 27.
Both decoders must reproduce the expected grid from exactly 10,140 packed
bytes. Leave the native cursor in range. From the Pokédex, press Right,
then Down three times. Open Guide with A, press B, then press A again.
Only Guide should have a red border on return and A should reopen it.
Also enter Guide by touch after selecting Options with the D-pad. Check
every frame of the press for a second highlight. On exit, compare brightness
across all four rows during the fade and the whole lower screen after it.

In Options, use R twice then L to reach Difficulty from below. Change the
value, press B twice and compare the entire list with the edited screen.
Repeat with Y and B. Discard, reopen and check the original value. To measure
responsiveness, compare the same save, controls and emulator. Report the first
stable display separately from the earliest successful action after entry.
Test one frame earlier and repeat the same procedure after closing the page.

The installer preserves the loaded size of overlay 1. Its compressed length
grows from 109,652 to 109,672 bytes within verified padding. Check both the
file end and the overlay table size word, then calculate the table CRC with
both changed records. Two decoders must reproduce the identical loaded data.
Check the outdoor edge colors, the two sign palettes and the three midday
lighting records against the expected hashes. Test sign reversals at every
offset, including a queued replacement. Inspect a daytime town, a city,
the waterfront and a night scene on both displays.

The asynchronous terrain loader uses the same 8 KiB limit
for its first and subsequent reads. Recheck all 676 models if the terrain
archive changes. The largest model takes eight reads in the existing 60 KiB
buffer. Keep the synchronous warp loader, texture binding, cancellation and
collision data handoff intact. No save layout or file offset changes are required.
For a change to an archive, check its directory and all member bounds before
updating any assembly constant. Run the field tests, then compare the
first step, both crossings of the southern Goldenrod boundary, repeated
reversals across the northern cell boundary (X 358, Z 335–336) and an
indoor exit from identical raw-save copies. Count emulated frames between
game updates from a zero counter, including a tick on the first frame.
Reject missing samples. For held directions, compare changes in a central
224 × 112 region at (16, 54) between the first and last steps of each
straight leg on foot and on the bike. Other actors can change this region.
Report the delay to the first change at or after movement separately.
For the Blackthorn City Poké Mart exit, measure consecutive frames with
both screens black. Keep host runtime separate from all three measurements.
Check the westbound walk past X 270, Z 261 in Olivine City at several
starting delays. A single departure can hide a frame lost on that tile.

For regional comparisons, test all 20 settlements and record Indigo Plateau
separately. Use identical disposable starts, including the terrain height,
direction and follower position. Check the actual map transition, route,
object count and save integrity. Compare only the shared uninterrupted
steps of each walk. Stop at a blocked tile, a turn or a map change. Test
continuous entries separately from movement within town. Approach Cinnabar
Island by Surf and measure the Saffron and Cianwood gates as scene changes.
Keep the screen-black count separate from the longest game update interval.
Do not time two updates observed in the same frame as separate intervals.

```sh
export PYTHONPATH=source:source/distribution
python -m sgp131.update build "$PREVIOUS" "$CANDIDATE" --charmap "$CHARMAP"
python -m sgp131.update verify "$PREVIOUS" "$CANDIDATE" --charmap "$CHARMAP"
python source/run_tests.py --richiedi-compilatore --jobs 2 --json "$RESULTS"
python -m distribution.prepare_release 1.3.5 --inputs "$INPUTS" \
  --references "$REFERENCES" --rompatcher "$ROMPATCHER" --charmap "$CHARMAP" \
  --guide-image images/guide-EN.png --guide-sha256 "$GUIDE_SHA256" \
  --location-notes "$LOCATION_NOTES" --output "$STAGE"
```

`INPUTS` is a private JSON object mapping `clean-us`, the five
`plus-1.3.4-<lowercase locale>` inputs and five `target-<uppercase locale>`
outputs to verified paths. Add the previous ZIP under `previous-package`
to generate the other 40 sources' updates by composition. Supply any of
those Plus images by source ID for direct validation on their complete
bytes. Omit the previous ZIP if all 40 are supplied. For an exact replay,
follow the [recorded source selection](../distribution/README.md#135-single-download). `REFERENCES` holds the four pinned developer inputs.
Set `LOCATION_NOTES` to `source/distribution/documentation-1.3.2.json` and
`GUIDE_SHA256` to the hash of `guide-EN.png` in [the gallery](../../images/captures.json).
Use the pinned Rom Patcher JS checkout. To review English
documents alone, replace `--inputs`, `--references` and `--rompatcher` with
`--preview-en --candidate "$CANDIDATE/EN.nds" --retail "$USA"`.

The full stage renders 18 PDFs and 15 cheat files, builds the five primary
patches and 230 direct routes including those primaries, then reopens the
ZIP and developer inputs.
Review the rendered pages and the generated `release.md`. Only a verified
full stage can supply a new contract, delivery pin and replacement set for
`guides/current/`. Check each release page against the matching tag. Keep
the previous public download intact until the successor is approved.

Write for experienced players. Use the local names of places, items and
commands. Give the consequence, cost and exception that matter in play.
In this game IV changes can affect breeding and Hidden Power. Keep that
distinction visible. Check wrapping with the actual glyph widths on both screens.

### Normal 1.3.5 composition

The [successor](../sgp131/update.py) runs two ordered passes on each
authenticated 1.3.4 input. The first installs the UI, field code and
[Cherrygrove shore](../sgp131/field_atmosphere.py). The second installs
the [cartridge readers](../sgp131/menu_reads.py), [pocket ordering](../sgp131/bag_order.py),
[battle Bag guards](../sgp131/bag_battle.py) and [missed bite fix](../sgp131/shiny_pending.py).
The battle sprite setter stays in the isolated comparison.

Compile the scene and resident bridge with the same heap profile.
The [compiler](../sgp131/ui_compile.py) keeps the historical profile
by default. The successor opts into 128 KiB for Options and 224 KiB for
the Guide. Check all four entry points, the predecessor bridge and the
new bridge separately. Preserve the gap before the cartridge readers.
The [space calculation](../sgp131/update.py) runs on the encoded members
and again on the final archives. It includes both text resources for the
Guide and requires 8 KiB free in each scene. Revisit the calculation
if the app structures, number of background buffers, allocation headers
or pool sizes change. Exercise both profiles in the ARM heap tests.

Check all gaps within each pass. Four calls inside the field reader
change twice. Verify the first reader before redirecting those calls,
and verify both the new branch destinations and the surrounding bytes
afterwards. Reject every other overlap. The final image must pass the
title, Continue, Options, field menu, shoreline and overlay CRC checks.

Test an insertion at the front of a full pocket, duplicate IDs, residual
IDs with zero count, gaps and aligned and unaligned buffers. Compare the
actual stack bytes and the native inner loop counts. For an old Wi-Fi
value of 1, check that Options displays Original and preserves the byte
when another setting changes. Only an explicit change to the Wi-Fi row
may replace it. Test slots 2 and 3, dismissal and the configuration utility
separately from connectivity.

For the wave effect, compare the west beach in Cherrygrove City at midday,
dusk and night. Verify other coasts using the same frames. Check palette
indexes, transparency, transfer sizes, scheduling and teardown. Compare
the same camera and clock after leaving and returning.

### Isolated menu and battle comparison

The [trial builder](../sgp131/menu_trial.py) accepts only the five
[December 24 reference images](../sgp131/data/menu-trial-1.3.5.json)
and works on one language per invocation. Use the same toolchain
as above. From `source`, set `BASE` to an absolute private directory containing
the five `LANG.nds` inputs. Set `TRIAL` to a new directory outside the source
tree. Set `CANDIDATE` to the normal build directory. Use identical
arguments for trial build and verification.

```sh
python -m unittest sgp131.test_menu_reads sgp131.test_menu_trial sgp131.test_bag_battle sgp131.test_battle_motion
python -m unittest sgp131.test_update sgp131.test_bag_order sgp131.test_field_atmosphere
SGP_TRIAL_ROM_DIR="$BASE" SGP_SUCCESSOR_ROM_DIR="$CANDIDATE" python -m unittest sgp131.test_bag_battle_rom sgp131.test_menu_trial_rom
python -m sgp131.menu_trial build "$BASE" "$TRIAL" --language IT --features glyphs
python -m sgp131.menu_trial verify "$BASE" "$TRIAL" --language IT --features glyphs
```

| Selection | Change | Check against the same input |
| --- | --- | --- |
| `glyphs` | Keep 16 immutable font reads in 1,088 bytes of reserved memory | Pocket switches, repeated text, both screens, file cursor and short reads |
| `archives` | Index 23 directories and resolve two member tables directly | First input, return to the field, scene changes and native fallback |
| `pockets` | Compact occupied slots in order after use and skip sorted or empty ranges when adding TMs, HMs or Berries | Compare every slot, empty gaps, duplicate items and stale IDs with the original routines |
| `bag` | Check the first stack against the native 99 or 999 limit and cap each temporary battle row at 36 entries | Space query, insertion, cancel, last item, consumption, full extension and save recovery |
| `shiny` | Release a pending result when its encounter is discarded | Missed bite, search, capture, escape, KO and fixed encounters |
| `motion` | Return from the native sprite setter directly | Entry, moves, copied sprites, capture, KO and animations off |

Omitting `--features` enables all six. Inspect the input hash, selections,
changed spans and output hash in `trial.json`. Verification rebuilds the
expected edits and checks every other byte against the input. Keep trial
images private and separate from distribution. The release manifest, game
version and save format stay unchanged.

Run the registered Shiny route, transaction and persistence suites as well.
The cartridge tests simulate selected services. Follow them with real raw-save
copies, an in-game save and a cold restart. Compare the first accepted input
and its immediately preceding rejected frame on the same route. Report black
screens and cartridge requests separately. Fewer reads alone cannot establish
a frame-time improvement.

#### Trial results

The [December 25 measurements](../../CHANGELOG.md#development-tools) compare
the [December 24 inputs](../sgp131/data/menu-trial-1.3.5.json) with private builds.
The Italian menu tests used the same advanced save on the macOS melonDS
software renderer. Each input boundary includes a failed attempt one
frame earlier. Reopening measures the first successful touch, which may
precede the last visible change. These tests do not measure device FPS,
processor use or free RAM.

| Isolated change | Observation |
|---|---|
| Font cache | Pocket switch requests fell from 261 to 144. Guide, Pokémon and Pokégear took one extra frame to reopen in this run. All three improved with the archive index enabled too. |
| Archive index | Opening the Bag took 604 requests instead of 1,025. The first command moved from frame 86 to 81. After closing the Bag, the first successful touch moved from 98 to 93. |
| Pocket ordering | After discarding the Black Flute, the last occupied extra slots moved on frame 1 instead of 2. The list still refreshed on frame 12. |
| Bag limits | Selecting and canceling a Sitrus Berry from a stack of 999 matched the original battle. ARM tests exercised the bounds of the temporary lists. |
| Pending encounter | After a missed bite, switching shiny modes succeeded with one encounter generated and no further draw from the tracked generator. |
| Sprite updates | On the same wild battle, 4,800 samples and 23 captures matched the original. The shorter instruction path produced no measurable frame gain. |

Use the full border to locate the active icon. A single corner pixel can
move during the selection animation. For field input, sample both halves
of the two-frame update cycle. On Route 34 and in Blackthorn, each build
took nine frames for eight starts and ten frames for the other eight.
The two-phase check for taking an item back from Raichu found the same
37 and 38 frame thresholds on both builds.

Check the encounter and move before comparing battle timings. With the
same inputs, the combined trial encountered Camerupt where the original
met Grumpig. Surf knocked out Camerupt. In a separate capture, wait for
Earth Power to finish before reopening the Bag. Both Ball counts persisted
on returning to Route 45. A fixed delay from the Grumpig battle can send
the next command during the attack.

Two additional replays matched each opponent by adjusting only the waits
before the encounter. Grumpig also matched the initial battle RNG state.
For each opponent, repeat the same menu sequence with one extra frame
before the first touch. Count from each touch until the lower screen stays
within the reference page's final 64 frames of animation. Averaging the
two starts for each opponent, 12 of 17 transitions were faster and five
were unchanged. Returning to commands from either the Bag or the party
saved four frames on average. Individual transitions could differ by one
frame in either direction. This check measures display timing only.

<details>
<summary>Trial SHA-256 identities</summary>

| Profile | SHA-256 |
|---|---|
| IT glyphs | `6000d4466f9ac21160f3b12145d4c4cab99dd1372d0e3061b9a6647be7528502` |
| IT archives | `cf16348575ed3be15e6292518ee338878c140cc4fd03b06050cc0fa271a6dc2a` |
| IT pockets | `a0496622dd8a0f40355788f46dbe8b73dfbc1973ae92299f2db42635e3c4f393` |
| IT bag | `ac5d4203c0af7431095e1cae519152a1257c1568c8d0c3e5b8bdaf87ebb75db4` |
| IT shiny | `01516fb9fc468396e7195f3b091e50eb5d786fee7c351c6b85b05a4c5c516f5f` |
| IT motion | `45a87451792f97cbd52ca186d1994132ea9dc091d5130504ca9dcd50212dce8c` |
| IT combined | `8141d1b9ebc8615b8cd4c0a0325c1b15718695c98ff30c0af11232e7dd2ebe72` |
| EN combined | `22eaabb7de51c61c4f28cf05158053d2a08761c5cffeb9c28e6522df1d0dbefd` |
| FR combined | `4ebffb2a7ea2538a2bf5692e4777d8d91ebf079344ace4235dbd8e86235e937a` |
| ES combined | `cbbdcd1bf8ff044b3c76f787eb60d7d108996b998943637c057d0ec610327a8f` |
| DE combined | `ed0292c491dd332b5bf15ab2c6750b7b5356ffbe76a9736f83b0f42f25e04b36` |
| Menu and field runtime | `a3f7385510eec9f66f669a63743e99d5097f4f9aa044c9b61b6cd6d1d8e17381` |
| Save matrix runtime | `81e58a86e3d055696d7a661eca9e91e9e23f7a06a1dcd862badd78d4c58877e1` |

</details>

### Where the version appears

Compare the [release series](../distribution/release_series.py) with the
latest published tag. Reuse an unpublished version throughout its review.
Add the next patch number once for a new game release. Documentation and
tooling changes alone keep the current number. Never replace a published ZIP.

| Surface | Owner and acceptance check |
|---|---|
| Title screen | The version is rendered into graphics tiles. Start from `title_pixels`, `_edits` and [the glyph renderer](../sgp131/identity.py). Check glyph coverage, tilemap, width and the rendered title on the final image. |
| Continue / New Game | Preserve the predecessor bank check at `onboarding_version.TITLE_ID`. For 1.3.7, the visible label comes from [first_text.py](../sgp131/rules137/first/first_text.py). Check width and the rendered title strip in all five languages. |
| Plus Settings | In the 1.3.4 layout, key 2 in member 51 of `a/0/3/8` holds the version. The ARM9 descriptor records the member CRC. Inspect `settings_member` and `_settings_edits` in the finishing stage. Revalidate layout and width for a new label, update the CRC and open Settings on the same save. |
| Native Options | In the [three-page layout](../sgp131/rules137/options_hg/), verify the upper-right version on every page, including after loading an existing save. Check the title, Continue / New Game and Options in each of the five languages. |
| Compiler and tests | Pin the actual compiled payloads, resource sizes and ownership for changed source. Update the relevant runtime/build checksums when their inputs change. Add successor tests for all three surfaces and wrong-predecessor rejection. [1.3.4 regression examples](../sgp131/test_release_134.py) |
| Package and manuals | Create `game-<version>.json` and `release-<version>.json` under `source/distribution`. Review version admission in `player_package.py`, `reference_docs.py`, `illustrated_guides.py`, `player_notices.py` and `source/localization/cheats.py`. Check visible PDF titles and body, filenames, links, input/output hashes, route counts, covers and ZIP folder names. |
| Public source and release page | Review README, CONTRIBUTING, CHANGELOG, the technical index, the current validation report, build and distribution guides, guide index/catalogue and release-note template. Render the template with the release series and check for unresolved fields. Compare the template's written route counts and device claims with the new evidence. Keep historical screenshots captioned with their original builds and old save/patch identities intact. |

Use the preceding tag as a search term across source and documents. Classify
each hit as an active display, a predecessor input, a historical report or a
test fixture before editing. The older tables and hashes are used to rebuild
and update existing installations. A longer version string may also require a
different tile allocation or text bank layout.

## Package and publish a stable release

Run the [versioned packager](../distribution/README.md) with an **explicit**
`--contract`. Retain every supported Plus ID, add each predecessor once,
select the version's retail baseline and supply all five target paths.
Check complete inputs or use the pinned previous ZIP for older Plus routes.
Derive the route count from `routes_by_target`. Public release retention and
the number of recognized update inputs are independent.

Start with the exact five approved images. If a staged directory already
exists, compare its target hashes, documents, screenshots and verification
report to the current build. Reuse it only if they match. Otherwise prepare
the new package in a fresh directory. Preserve the earlier evidence under
its original identity. Repeat affected tests after any target change.

1. Generate each language's Installation and What's New PDFs with
   `reference_docs.render_player_documents`, its cheat files with
   `localization.cheats.generate`, and the eight shared English manuals with
   `illustrated_guides.render_current_guides`. Use authenticated retail and
   successor files. Check the rendered pages, glyphs, links, languages and
   full SHA-256s. Admit reviewed public PDFs in [the catalogue](../../guides/catalogue.json)
   and the public file list. Record the exact document and cheat hashes in
   the release contract before packaging.
2. Build the single multilingual ZIP. Check the five primary USA-based
   patches, every direct route with xdelta3 and the pinned Rom Patcher JS, all
   ZIP inventories, guides, credits and four immutable developer inputs.
   Reopen the finished ZIP independently. Record final byte length and SHA-256.
   Update [build-input-delivery.json](../distribution/build-input-delivery.json)
   with the final container and member identities and test developer-input
   retrieval from that ZIP. This pin lives outside the container.
3. Generate the release page from the [template](../distribution/RELEASE-NOTES-TEMPLATE.md).
   Lead with what players can do in this version. Use the actual menu names,
   commands and exceptions. Keep the game overview, screenshots, credits and
   community links. From 1.3.7, the **Latest update** section contains only
   `Bug fixes`. Keep individual fixes and test results in the changelog and
   validation report. Preview the rendered page. Match the five installation
   guides and five primary patch names to the ZIP. Check linked files in the
   candidate tree, then open the links once the tag is available.
   The one player download must point directly to
   `Sacred-Gold-Plus-<version>.zip` for all five languages.
4. Work directly on `main`. Explicitly stage approved new public files with
   their allowlist entries. Review the actual staged diff and run
   `git diff --check`, `git diff --cached --check` and
   `python3 .github/check_public.py`. Run the relevant suites and the
   [release tests](../README.md#run-the-tests). On an up-to-date origin,
   inspect **every outgoing commit**, including added-then-deleted files.
   Stop if any intermediate tree contains private material. After approval,
   push just the reviewed branch with `git -c push.followTags=false push origin main`.
   Verify remote main and successful [Public checks](../../.github/workflows/public-checks.yml)
   on the exact candidate commit. CI checks the public files and Class A
   tests. It does not build the game or publish a release.
5. Publish one final, numbered `X.Y.Z` release with an annotated tag on that
   tested commit. Push only that tag. Stage exactly one asset in the draft,
   the multilingual ZIP. GitHub's automatic source archives are separate.
   Verify the ZIP name, length, digest and release notes before going live with
   `draft=false`, `prerelease=false` and Latest. Confirm the remote tag peels
   to the tested commit and `/releases/latest` resolves to the new version.
   After an interruption, check the tag, draft, published page and asset
   before resuming. Never overwrite an upload to resolve a mismatch.
6. Follow the actual download link without signing in. Check the full byte
   count and SHA-256 against the independent delivery receipt, reopen the
   archive and repeat the [recovery checks](../distribution/README.md)
   from the matching source tag. Verify the preceding stable download
   against its own tag and receipt too. Check the rendered filenames, links,
   screenshots and guide index from the public page.

### Keep the current release and one fallback

The public GitHub inventory after a completed release consists of **the
current stable release marked Latest and its immediately preceding verified
stable release**, each with its original tag and ZIP. A preview or a draft
cannot fill either slot. Check the release list **and** remote tag list.
Promote and verify the new release before retiring anything. If publishing or
download verification fails, the previous known-good downloads remain available.

For each release outside those two slots, record its tag object, peeled
commit, release ID, asset names and digests. Check that the retained builds
can still obtain every external input and that the required source commits
remain reachable. Check the retained tags' own delivery manifests and any
documentation links used by players. A reference to an old ROM hash in an
updater contract remains valid when that release leaves the download list.
During authorized release maintenance, remove the identified superseded
release and matching remote tag, then repeat both inventories. A failed
partial retirement resumes by checking which exact object still exists.
Never move a tag to a new commit, reuse a retired version number or rewrite
published source history. The [GitHub CLI reference](https://cli.github.com/manual/gh_release_delete)
documents the distinction between removing a release and removing its tag.

After verification, stop all producers and readers before removing any
temporary files. Remove only reproducible intermediates whose inputs and
rebuild procedure have been verified. Keep original inputs, supported
updater sources, saves, rollback copies, source history, tests and unique
evidence. Record what was retained and how much space was recovered.

### Optional Hackdex distribution

Use one permanent project page. For a catalogue accepting HeartGold USA,
select the five `Optional-Updaters/<language>/Patch/*-from-clean-us.xdelta`
members from the verified GitHub ZIP. Apply each to the exact US base with the
Hackdex decoder and compare the full result with the matching language target.
Link to that tag's public guide index and regional installation instructions.
Use **Custom** for the five active variants and **Current** for direct patch
downloads. Keep a working link to the previous stable GitHub release for
players who need the fallback. Check these references on each rotation.
Verify all five downloads after a change. If a partial update fails, restore
the previous selection, public version name and matching documentation links.
The [creator FAQ](https://www.hackdex.app/faq#creators) covers initial review,
screenshots, attribution and the AI disclosure.
