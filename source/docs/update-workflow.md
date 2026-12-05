# Repeatable update and localization procedure

Use this page for 1.3.2 and later updates. Historical reports retain their original
candidate identities; add new evidence rather than relabelling an older test.
Proprietary inputs and private validation evidence remain outside the public
source tree.

Start from the [latest published release](https://github.com/Umberto-DEV/sacred-gold-plus/releases/latest)
and read the game and package contracts for that exact tag. The 1.3.4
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
| Shared core, compiler/input pins and activation | `source/README.md`, `sgp131/README.md`, actual workbench receipts |
| Save layout, migration and preserved fields | repository save requirements, event-bank/Plus/Bag owner sources, existing raw-save comparisons |
| Exact candidate acceptance | a new dated/versioned report under `docs/validation/`; [physical test method](native-hardware-validation.md) |
| Player PDFs and notices | each locale's `documents.json` for installation/news; `guides/catalogue.json`, `distribution/package_workspace.py`, original guide helpers and the clean-retail baseline |
| Cheat compatibility | each locale's `cheats.json`; `localization/cheats.py`, exact target identity and native preimages |
| Source routes and package identity | game/package contracts under `distribution/`; documentation-only identity in `documentation-1.3.2.json`; `distribution/README.md` |
| Player release page | `distribution/RELEASE-NOTES-TEMPLATE.md`; maintenance notes stay “Some bugs fixed.” |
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
5. Generate translated manuals from the final target and matching clean retail
   baseline. Verify numerical parity between languages and inspect representative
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

### Where the version appears

| Surface | Owner and acceptance check |
|---|---|
| Title screen | The version is rendered into graphics tiles. Start from `title_pixels`, `_edits` and [the glyph renderer](../sgp131/identity.py). Check glyph coverage, tilemap, width and the rendered title on the final image. |
| Continue / New Game | The native onboarding text bank contains the title at `onboarding_version.TITLE_ID`. Check the expected predecessor string, native glyph encoding, terminator, offsets and bank size. Open Continue on an existing save. [Bank codec](../sgp131/onboarding_version.py) |
| Plus Settings | In the 1.3.4 layout, key 2 in member 51 of `a/0/3/8` holds the version. The ARM9 descriptor records the member CRC. Inspect `settings_member` and `_settings_edits` in the finishing stage. Revalidate layout and width for a new label, update the CRC and open Settings on the same save. |
| Compiler and tests | Pin the actual compiled payloads, resource sizes and ownership for changed source. Update the relevant runtime/build checksums when their inputs change. Add successor tests for all three surfaces and wrong-predecessor rejection. [1.3.4 regression examples](../sgp131/test_release_134.py) |
| Package and manuals | Create `game-<version>.json` and `release-<version>.json` under `source/distribution`. Review version admission in `player_package.py`, `reference_docs.py`, `illustrated_guides.py`, `player_notices.py` and `source/localization/cheats.py`. Check visible PDF titles and body, filenames, links, input/output hashes, route counts, covers and ZIP folder names. |
| Public source and release page | Review README, CONTRIBUTING, CHANGELOG, the technical index, the current validation report, build and distribution guides, guide index/catalogue and release-note template. Resolve `{{VERSION}}`, `{{RELEASE_TAG}}` and `{{IMAGE_BASE_URL}}`. Compare the template's written route counts and device claims with the new evidence. Keep historical screenshots captioned with their original builds and old save/patch identities intact. |

Use the preceding tag as a search term across source and documents. Classify
each hit as an active display, a predecessor input, a historical report or a
test fixture before editing. The older tables and hashes are used to rebuild
and update existing installations. A longer version string may also require a
different tile allocation or text bank layout.

## Package and publish a stable release

Run the [versioned packager](../distribution/README.md) with an **explicit**
`--contract`. In the private input mapping retain all supported source IDs,
add each newly supported predecessor once and supply all five target paths.
Derive the route count from `routes_by_target`. Public release retention and
the number of recognized update inputs are independent.

1. Generate each language's Installation and What's New PDFs with
   `reference_docs.render_player_documents`, its cheat files with
   `localization.cheats.generate`, and the eight shared English manuals with
   `illustrated_guides.render_current_guides`. Use authenticated retail and
   successor files. Check the rendered pages, glyphs, links, languages and
   full SHA-256s. Admit reviewed public PDFs in [the catalogue](../../guides/catalogue.json)
   and the public file list. Record the exact document and cheat hashes in
   the release contract before packaging.
2. Build the single multilingual ZIP. Check the five primary locale-matched
   patches, every direct route with xdelta3 and the pinned Rom Patcher JS, all
   ZIP inventories, guides, credits and four immutable developer inputs.
   Reopen the finished ZIP independently. Record final byte length and SHA-256.
   Update [build-input-delivery.json](../distribution/build-input-delivery.json)
   with the final container and member identities and test developer-input
   retrieval from that ZIP. This pin lives outside the container.
3. Work directly on `main`. Review the actual staged diff, run
   `git diff --check`, `git diff --cached --check` and
   `python3 .github/check_public.py`. Explicitly stage approved new public
   files with their allowlist entries. Run the relevant suites and the
   [release tests](../README.md#run-the-tests). On an up-to-date origin,
   inspect **every outgoing commit**, including added-then-deleted files.
   Push the approved source with `git push origin main`. Verify remote main
   and successful Public checks on the exact candidate commit.
4. Publish one final, numbered `X.Y.Z` release with an annotated tag on that
   tested commit. A private GitHub draft can stage the upload. Verify its
   single ZIP name, length, digest and notes before making it public with
   `draft=false`, `prerelease=false` and Latest. Confirm the remote tag peels
   to the tested commit, `/releases/latest` resolves to the new version and an
   anonymous client can download the asset. The previous stable release
   must still have its working public download.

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
