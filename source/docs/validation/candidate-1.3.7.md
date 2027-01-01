# Sacred Gold Plus 1.3.7 validation

## Release identification

Use the [final game hashes](../../distribution/game-1.3.7.json) and
the [ZIP receipt](../../distribution/build-input-delivery.json).
Several private test builds used the same version label. Where a
section lists other hashes, its measurements apply to that build.
The [intermediate hashes](../../distribution/intermediate-1.3.7.json)
belong to the stage before Challenge and the three-page Options menu.

## Summary Guide and other Plus screens

The five images below include the [Summary Guide](../../sgp131/rules137/summary/)
and the first-time setup described below. Each one was built from the
matching 1.3.6 edition and compared byte for byte with the result of
applying the last step to the preceding build.

| Language | Bytes | SHA-256 |
|---|---:|---|
| DE | 162932492 | `b518735c527b3094d138a65aa4231209a63f5fe28d884893fbf79ad7ecd7f442` |
| EN | 152786844 | `2570350f4b73fade5b84096bc93a3ae8afbc8b5080624a2da4aa57eae9a93de3` |
| ES | 162490072 | `bcbd81713b2c4018035098157d65799c95f7d88816c64f14769907d516de475c` |
| FR | 162560728 | `18b67b007d3ed212deee7eb483b06cac79a739639f461d9772e1868b09e65b46` |
| IT | 159029760 | `0bc93365709553b9b8bc926dbb138ac537053ea096319aa66fbd993689213814` |

### Reading the three pages

On 1 January 2027, melonDS on macOS ran the same party Summary sequence
in all five languages. The test used a six-member party and L=A.
Each run opened all three pages with the blue theme and message frame 5.
It then changed the frame to 4 in Options, applied a different menu
color and repeated the check. The second colors were red in Italian
and German, orange in English, green in French and sky blue in Spanish.
The 270 text areas across 30 screens fit, including the accent in GUÍA.

| Action | Observations | Frames to a complete page | Uniform lower screen frames |
|---|---:|---:|---:|
| Native move to stats | 10 | 6–7 | 0 |
| START | 15 | 6–7 | 4 |
| Change Guide page | 50 | 6–7 | 4 |
| Close Guide | 15 | 8–9 | 6 |

During the 3,730 frames checked from opening through closing, the
upper screen matched the stats page. The lower screen passed through
the native background without displaying a partial page. A prototype
had shown two rows of the previous background. The final controller
keeps the native background throughout the transition. A second test
stopped because it expected Options to return to the menu. The corrected
test checked the return to the field on the same Italian image.

The Italian touch run also checked the ends of the opening area, the
button edges, four points immediately outside Next, held input and
conflicting buttons. All six screens matched the button run. Closing
restored the graphics, party and field. These tests read the raw save
before and after the visit and found no changes. They did not save in
the game. The measurements count emulated frames and exclude controller
and display latency on hardware.

### Scope of the interface review

The Summary entry is independent of the four-category field Guide and
the first-time setup. The review also traced the in-game training and
reward conversations, party and Box shortcuts, Fly, field moves and
gift messages. Those additions use the game's existing dialogue,
list, party, Bag and map interfaces. This inspection does not cover
every possible event or every point on the touch screen.

### Setup and save checks on the final images

The five builds repeated all 21 setup and cold restart pairs in the
[first-time setup test](#start-save-and-cold-restart). All 1,501 captures
matched the earlier runs, including the 90 help openings and six
welcome screens. The test read back the name after the original
introduction and again after Continue. It checked the saved settings
for both Apply and Cancel, including the extra Italian Challenge case.

A separate upgrade test passed all 300 checks on 12 copies of raw
saves in the five languages. The cases included saves from 1.3.6
and 1.3.5 in Italian and English, saves without Plus settings and
saves with expanded Bag data. In each case, the file written by
in-game SAVE matched the file after a cold restart and after
visiting the menus. The source files stayed unchanged.

Five additional new games reached the bedroom and responded to
movement. The title, initial settings and Options screens all showed
1.3.7. For every language, captures of the title, Options, Guide
categories and first article matched the pre-setup build. The new
initial settings page replaced the old prompt in all five.

Readback matched the localized menu, help and welcome strings.
All 829 ordinary message banks matched 1.3.6 in the corresponding
language. The Guide bank retained the same 467 topics per language
with the English accent correction described below. The layout check
covered all 2,926 pages and 10,226 lines. These are storage and layout
checks. They do not establish that every dialogue was played through.

### Optional codes and release files

The Italian build ran two more upgrade tests on separate copies of the
same existing save. The first ran without codes and the second used
the four active codes in their original order. Both passed 25 checks
through Continue, SAVE, a cold restart and a return to the menus. The
two saved files were identical, including the party, PC storage,
expanded Bag and settings. The earlier Italian build with the new
Options layout produced the same file from this input. These runs
used a local emulator. They do not exercise every code effect or
verify the current state of a physical installation.

The release archive contains 280 routes from 56 accepted inputs to
five final editions. Each of the five primary patches was also
applied locally with the WebAssembly decoder used by Hackdex to the
same HeartGold USA Rev. 0 backup. All five outputs matched the table
above. The 15 code files matched the generated documents and catalogs.
The PDF check covered 18 documents and 292 pages. We rendered the
60 pages in changed documents and checked the new START instructions
on page 2 of each localized What's New PDF.

### Local test runner

The compiler-required run passed both classes. Class A executed 4,147
methods and reported 605 skip events. Class B executed 180 methods
and reported 726 skip events. The skips include older private ROMs
and prototype inputs that were unavailable. Method and skip counts
are separate from the runner's legacy collection count.

The 1.3.7 rules and label suite ran 104 methods and the 1.3.6 to
1.3.7 TM suite ran six, both without skips. Separate checks passed
for Challenge, Options and the build and documentation tools.
These checks do not certify every save, physical device or playthrough.

## First-time Plus setup

The following measurements and hashes are from the preceding build,
before the Summary Guide received its new layout.

[Plus Options](../../sgp131/rules137/first/) opens before Professor
Oak's introduction in a new game. An older save without Plus settings
gets the same list on Continue. A valid Plus record skips the list.
The save layout is unchanged.

| Language | Bytes | SHA-256 |
|---|---:|---|
| DE | 162932492 | `f7bd93fc0b53bc19467dc537c8206a1e926550d251a65d3a09f2c15697e982df` |
| EN | 152786844 | `594ae5945026d7eb48610630baf969c9d9049d3fedbbee4b6a927ec09630e508` |
| ES | 162490072 | `8c5c1dfabbe0f96dd628275e0e3fd309239abd5a4c85f808bc82f20bb9ebf15f` |
| FR | 162560728 | `803c3daddfcff50eb00f7f90c1ec4d9e32604597478b525557b4e3e7b92992fc` |
| IT | 159029760 | `b4eaaeec9971821a779cd9ef27d57a9d3d1a0f459f47202c6bbd8544a34f36d5` |

The setup code uses 3,760 bytes of a 3,776-byte slot and 1,480 bytes of
a separate 1,536-byte slot. Six ARM9 ranges and two pointers in overlay
36 differ from the Native Options build. Overlay 36 stays at 792 bytes
compressed. Both decoders agree on its 864-byte contents. The native
overlay 53 entry points replace the automatic three-page Plus tutorial.
The Summary Guide entry points and field Guide are separate.

### Start, save and cold restart

On 1 January 2027, melonDS on macOS ran 21 pairs of processes on
the five images above. The first process applied or discarded a draft
and saved through the game. The second started from the raw save and
checked Continue and all three Options pages. Each language had a new
game and a save without Plus data for each button. The extra Italian
case used Challenge.

| Action | Language | Saved rules | Result after Continue |
|---|---|---|---|
| A, new game | All five | `0x3256477f` | Custom, starter and catches, frame 2, light blue |
| A, new game | IT | `0x335647e0` | Challenge, frame 2, light blue |
| A, Continue | IT, EN, DE | `0x3256477f` | Starter and catches, frame 20, red |
| A, Continue with starter received | FR, ES | `0x3256477e` | Catches only, frame 20, red |
| B, either entry point | All five | `0x0` | Initial settings, frame 1, blue |

The draft left the save file unchanged. SAVE wrote two matching Plus
records. All 21 cold starts skipped setup. Opening Options left the
file unchanged. The new games reached the original tutorial, character
selection, name entry and the bedroom. Continuing an existing game
kept the player profile and location.

The test harness initially expected the wrong character for the timed
Spanish input sequence. The run stopped before saving. After correcting
the expectation, all 107 earlier captures and nine memory samples
matched on the repeat. The table counts only the completed runs.

### Text and display checks

The comparison covered 604 panels and 1,230 frames across 90 help
openings and six welcome screens. Help appeared on the lower display
within four to seven frames. The whole welcome appeared on the upper
display within four to six frames. The lower Poké Ball stayed unchanged.
Tests covered automatic dismissal, A and B. These timings count
emulated frames and exclude physical input and display latency.

For each language, readback matched the 79 menu strings and 52 help
and welcome slots, including padding entries. All 829 ordinary message
banks matched the same language in 1.3.6 byte for byte. The only other
member of this archive is the field Guide. Its English text restores
the accent in Pokémon. The other four Guide members matched 1.3.6.
All five layouts fit, with 467 topics each and 2,926 pages in total.
The comparison covers stored text and the tested paths. A full
playthrough in every language remains unverified.

### Upgrading older saves

Twelve independent raw-save cases passed 25 checks each on these images.
The set included English and Italian saves from 1.3.6 and 1.3.5,
older saves with and without Plus settings, and French, Spanish and
German saves. Each run used a separate copy. Checks covered the selected
save bank and generation, party, PC storage, Day Care, expanded Bag,
Pokédex, location and Plus settings. Each new save stayed byte-identical
through a cold Continue and opening the menus. The input files stayed
unchanged.

Five additional fresh starts reached the bedroom and accepted movement.
The title, first setup and Options screens showed 1.3.7 in all five
languages. Title, Options, Guide categories and the first Guide article
matched the separate screen reference for each language. The first
setup changed as expected.

A separate Italian run opened the stats page in Summary. START opened
the three-page EV and IV help, A and the D-pad moved between pages,
and B returned to Summary. The initial attempt stopped before this
check because the test expected zero passive counters. The completed
run verified both native frame counters by name, with cheats and
freezes disabled.

## Previous first-setup build

This earlier build replaced the prompts after Professor Oak’s
introduction and on Continue
for a save without Plus settings. The title no longer claims the save
comes from a particular version. The in-game Options menu remains
available after setup.

| Language | Bytes | SHA-256 |
|---|---:|---|
| DE | 162932492 | `18429b05490c176fcce54d38154887d665b1e0e907045376cf9d6996afce7868` |
| EN | 152786844 | `82e7f3c3bfd8a3393bfa2d4bf2ca30b02623d90a096082464a286d483361f796` |
| ES | 162490072 | `50cac39daf2391d6f78ba7c4ec75b3c78db0304d75e016c4b43132d8d6a5f547` |
| FR | 162560728 | `d327eecf7d8fe81f0fd6b0f07f289a97c55e54c39a31cf6210a5644351294892` |
| IT | 159029760 | `cf28cae255d7233a6d50a2d9606251d8dae7e954b3a54cd455deea0ebd04046a` |

The full source build started from all five published 1.3.6 targets.
Each result matched a separate build that installed only the new setup
over the corresponding Native Options image. The three changed
regions hold localized text and palettes, the menu controller and the
two entry points. The existing save layout and the field menus stay
in place.

## Earlier setup checks

The five builds listed under [Native Options](#native-options-build) were each started with and without existing
Plus settings. The title, initial setup and Options showed version
1.3.7 in all five languages. The [four gallery images](../../../images/captures.json)
were first captured from the English and Italian editions after an in-game save and a
cold restart. Across all five languages the 20 repeated menu views
matched the corresponding first visits byte for byte.

On 1 January 2027 the five editions also passed a new-game start
and movement check in melonDS. The title, initial setup, Options,
Guide categories and a Guide article matched the separate gallery
run pixel for pixel in each language.

Twelve raw-save runs passed 25 checks each. They included direct
upgrades from 1.3.6 in English and Italian, older saves with and
without Plus settings, and a save in each of the other three languages.
Each run used a separate copy. After Continue and an in-game SAVE,
the new save file stayed byte-identical through a cold Continue
and reopening the menus. The check compares the saved result with
later reads, since saving advances the save generation.

## Native Options build

### Faster topic scrolling in the Guide

The five images below include the Move Pokémon and Options changes
measured in the preceding build. The new Guide list reuses up to four
rows when moving by one topic. It checks the source bank and compares
the text and layout before copying each row. Articles keep the previous
rendering budget. The release version on screen remains **SGP v1.3.7**.

| Language | Bytes | SHA-256 |
|---|---:|---|
| DE | 162932492 | `5f60a9a0f1e5fa844b9635be71bbc575621d63381e0baa1d363de705057345db` |
| EN | 152786844 | `117a12e35e6f7df067aa7241a77d297c4ab44a7218e549b51901a2e6f9c25591` |
| ES | 162490072 | `fd5fd16e9e2c1cb9767cb2fb3dbf97ecb2625cb70634a234602b7f2ab39f54d5` |
| FR | 162560728 | `fcce166d4043b3737da6ca98a8a6377be9a1b14af7d6aa9dd56c50899cef6508` |
| IT | 159029760 | `eb37595faaf8ce5fb055d99d00bd47b067e8e6f7532ecb43139ba3252319e792` |

With the same held direction on the Mac emulator, we timed the fifth
move in a five-row topic list from the selection sound request to the
change in the selection area. In every language it took five frames
in either direction, down from seven going down and nine going up.
Each build produced the same 34 final screen checks per language and
the same seven repeat sequences. The screen update timing between
those checks varied. In Italian, 19 of 50 first sound requests came
one frame earlier, 12 one frame later and 19 at the same time.

A second Italian test compared 70 individual direction presses with
the preceding build. Both requested the correct sound once per press
one frame later. At a four-frame interval the old counter missed three
intermediate values on the return trip. The new one showed all three.

| Complete upper screens observed before the next press | Previous | Current |
|---|---:|---:|
| Four frames apart, pause before reversing | 7/10 | 10/10 |
| Four frames apart, reverse immediately | 5/10 | 10/10 |
| Six or eight frames apart, both patterns | 40/40 | 40/40 |
| Forty frames apart, reference sequence | 10/10 | 10/10 |

The peak emulation cost increased in 67 of the 70 input windows. The
largest single frame took 5.072 ms versus 5.012 ms. Each version ran
once in this comparison. The measurements exclude the physical screen,
controller and speakers.

The Italian Move Pokémon test reproduced all 33 movement cases and
56 return sequences from the preceding build. Across 2,859 samples,
the cursor, held icon and sound requests agreed. Of the 69 primary
opportunities, 65 moved the cursor. The second press still failed
at four- and five-frame spacing in the grid and on the thumbnails.
Canceling with B left the PC records and raw save unchanged.

Four further Italian runs checked Left and Right on the Box 18 title
and an empty and an occupied neighboring slot with no Pokémon held.
The first pixel, first sound request, return to input and final screen
matched the preceding build. The title returned control 13 and 14
frames after the tap. Without a held Pokémon the first cursor change
took two frames after selection. Input resumed at four frames in the
empty Box and seven in the occupied one.

All 37 host tests passed. The new row test covers both banks, both
directions and all five destinations. It checks every word for 16
successful copies and 900 rejections in optimized and sanitized builds.
The source build reproduced all five targets from the 1.3.6 images,
including the C and C++17 battle comparison for Italian. Local patches
from US Rev. 0 and same-language 1.3.6 in each language, plus the
Italian update from `d2dbcc3e…`, produced the exact targets with both
xdelta3 and Rom Patcher JS.

The static checks covered all 31 distributed codes per language.
All 519 historical Italian references agreed with the preceding build.
The ten differences against 1.3.6 and the earlier Challenge build
still concern overlay 54. An installation requires a separate check
of the codes actually enabled on that device.

All seven save cases passed in 19 local emulator processes. In each
language a save without Plus data continued through Standard, Challenge,
a cold restart and a canceled edit. Twelve Options screens per language
matched the previous build. Both Italian capture cases started with a
full party and the expanded Bag. In Standard and Challenge the Graveler
in Box 18, slot 13 matched its deposited record after a cold restart.
All 12 output saves matched the preceding build byte for byte.

### Italian in-place update with an existing save

On 1 January 2027 the direct patch applied to a verified backup of the
Italian `d2dbcc3e…` build reproduced the `eb37595f…` target listed above.
Both builds display SGP v1.3.7. Check the full file hash to distinguish them.

Two independent copies of the active raw save went through Continue,
in-game SAVE, process exit and cold Continue in melonDS on the Mac.
One run used no codes. The other used the four enabled on the device,
in their original order. Both passed all 25 checks, including party,
Box storage, progress, expanded Bag and Plus settings. The new save
bank advanced by one generation. Both runs produced identical save bytes.

On the Android handheld, only the ROM changed at the original path.
Readback matched the full Italian target hash. The raw save, existing
save state, emulator settings, frontend configuration and all 519 cheat
entries and activation flags stayed unchanged. The four active codes
were outside the ten flagged entries. This checks compatibility during
the save sequence. On 1 January 2027 the maintainer confirmed the
Italian build worked on the handheld. This was a player check.
It does not cover every cheat or other hardware. Start with
**Continue** in the game.

### Faster D-pad input in Move Pokémon, Options and the Guide

The [builder](../../sgp131/rules137/options_hg/) reproduced each of the
following images byte for byte from the corresponding 1.3.6 input.
The Italian build also passed the C11 and C++17 battle comparison.
The previous three-sheet version below is the control for these timings.
Both show the same version on screen.

| Language | Bytes | SHA-256 |
|---|---:|---|
| DE | 162932492 | `3f1ad346f0e2111e8791bcd5b24d66c123b68b7c07879746a27d85013b7159ce` |
| EN | 152786844 | `ef4daafaf3c0acb4bd89b2d4092c9b41d5f9ec92a2a7473a2504e2764854fc0e` |
| ES | 162490072 | `1844d8a0c057df7bc1ca17648d21469d2b89dac28c79629ba41f44e196dcad11` |
| FR | 162560728 | `a1385ac71c0107c06506d341abd55abf8869a587ed79ba7df3e5644b8d3fed35` |
| IT | 159029760 | `56b933a5a33b73d6f827a1868e78c9bbecc77dc7dfb354077edb51ed1012d085` |

#### Carrying a Pokémon

On the Italian build, 33 paired trials started in Move Pokémon with
a full party and 112 occupied Box slots. We counted distinct presses
and held-key repeats separately from the moves used to return the cursor
to the start. Across 69 opportunities, the game accepted 65 moves, up
from 58. Each accepted move triggered one successful selection sound
request. The icon and cursor stayed together through two round trips
between Box 1 and Box 18. Canceling with B restored the original state.
The party, PC storage and raw save matched the starting data.

| D-pad test while holding a Pokémon | Previous | Current |
|---|---:|---:|
| Four presses six frames apart in the grid | 2 moves | 4 moves |
| Four presses six frames apart on the thumbnails | 2 moves | 4 moves |
| Two presses four or five frames apart in either area | 1 move | 1 move |
| A 36-frame hold in either area | 4 moves | 4 moves |
| Frames from selecting the destination to accepting input again | 6 | 4 |

The first input sample varied by a frame. The cursor reached its
destination two frames earlier relative to that sample. The game still
uses its own repeat settings in the PC. These tests cover D-pad movement
and cancellation. They do not measure touch dragging.

On the Box 18 title, Left returned control at frame 13 instead of 19
and Right at frame 14 instead of 20. The first changed pixel stayed at
frames 8 and 9 respectively. Both directions requested one selection
sound, retained the same final image and visited all 23 scroll positions.

Without a held Pokémon, the first cursor pixel still appeared two frames
after selection. The game accepted input again at frame four for the
empty cell and seven for the occupied one. On the occupied cell,
the details panel started to update at frame five. These timings,
the final pictures and the sound requests matched the earlier build.

#### Options and Guide lists

The Italian comparison used the same 7,575-frame sequence in each
build. The table shows when moves were registered during a single held
direction, in emulated frames from the start of the command.

| List | Previous | Current |
|---|---|---|
| Options | 2, 18, 26 | 2, 14, 18, 22, 26 |
| Guide categories | 2, 18 | 2, 14, 18 |
| Guide topics | 1, 17, 25 | 1, 13, 17, 21, 25 |

The four measured page transitions kept the layers together and reduced
the time with a nonzero scroll offset from eight frames to six. All 17
paired images of matching selections agreed. Both builds kept the raw
save intact. Guide topic lists covered two more rows in the same hold.
Their final images settled two frames later going down and four later
going up. The time to the first visual change stayed the same.

The first observer rejected a transient state load. A continuous replay
with the same inputs completed. Its sound check expected silence when
opening the Guide. Both builds requested sound 1562 at frame 12. A
separate comparison of the two recordings found the same events and
request frames outside the seven holds. The records do not identify
the caller of 1562.

We repeated the same continuous sequence on the English, French,
Spanish and German builds listed above and their respective previous
builds. All five languages had the same repeat intervals across seven
holds per language. The first repeat took 12 frames instead of 16.
Later repeats took four instead of eight. Each pair kept the raw save
unchanged and matched all 17 reference images at equivalent selections.
All four page transitions took six frames instead of eight.

The initial English check failed because it expected the Italian input
phase. We repeated both English runs and compared each build with its
own language. The exact first sound request still differed by one frame
in either direction in 31 French and 38 Spanish command windows.
The first request matched across builds in Italian, English and German.

Across the seven holds on each current build, the measured list area
changed three frames after the selection sound request for 29 of 31
moves. On the fifth move through Guide topics, the visible rows had to
scroll. The area changed seven frames after the sound request going
down and nine going up. These intervals start at the software request
to play a sound.

These measurements cover the game in the local emulator. They exclude
controller transport, physical display delay and speaker latency.

#### Save continuity and rebuild checks

All seven cases passed across 19 emulator processes. In each language
a pre-Plus raw save loaded, saved in Standard and continued after a
switch to Challenge. We checked the warm return to Options, a cold
restart and canceling an edit. Two Italian captures exercised an
existing Plus profile with six party members and the expanded Bag.
Graveler reached slot 13 of Box 18 and retained the same record after
a cold restart. Its IVs were 12/30/19/13/6/19 in Standard and all 31
in Challenge. Both had zero EVs. All 12 raw save outputs matched the
preceding three-sheet build byte for byte.

All 36 host tests passed. The first graphics test still expected a
four-pixel intermediate offset. It now checks both planes over the
complete 8, 3, 1, 0 sequence, including pauses when video memory is
unavailable. The static check found the expected references for all
31 distributed codes in each language. Of 519 entries in a separate
Italian comparison, all matched the preceding three-sheet build and
509 matched the older 1.3.6 and Challenge inputs. The ten differences
concern overlay 54. This check covers code references only. The
physical device, active cheat selection and personal save still need
their own validation before an update.

The two local patch decoders, xdelta3 and the pinned Rom Patcher JS,
reproduced the exact targets for all five US Rev. 0 conversions, all
five same-language 1.3.6 updates and the earlier Italian Challenge
candidate (`d2dbcc3e…`). This covers 11 direct routes. Full release
packaging and physical validation remain pending.

### Three Options sheets and native Guide frames

These are the earlier three-sheet control images built from the published
1.3.6 inputs. Use the SHA-256 to identify each build.

| Language | Bytes | SHA-256 |
|---|---:|---|
| DE | 162932492 | `f28b6360023b38b8cbd573a8f5d8d64b55f3d970a3b7c6c7273a5288c92f4e91` |
| EN | 152786844 | `019c7c210d39b6da91cfd466d1b9e66dae9a4534c9789d37e2e9bc9eb36e865c` |
| ES | 162490072 | `1374495d2daa0297d43f76ec495658a4a07d62d188dd71366a723b76bfc0639c` |
| FR | 162560728 | `8b950bd466e66e78be67b65d1bb3b79bde6649da25735dcfed44953e16900e06` |
| IT | 159029760 | `b47ffa8670ceacb0b80f1234a71d2963abcd0f03a92450877de8c576bc63eb24` |

#### Scrolling

In Italian, the route from the first row to the last and back passed
28 screen comparisons over 6,748 frames. With default settings the
last three rows are EVs and IVs, TMs and HMs, and Shiny mode. Custom
and Pro expand the third sheet in place. The test reached the last
Pro entry, retraced the same rows and checked that R stopped at sheet
three. The vertical and shoulder-button paths showed the same initial
row on each sheet.

| Down across a boundary | First change | Settled | Up, first change | Up, settled |
|---|---:|---:|---:|---:|
| Frame to Difficulty | 5 | 13 | 4 | 12 |
| Walk speed to EVs and IVs | 5 | 13 | 6 | 14 |

These timings count emulated frames from the start of the command
on the Mac interpreter. The test used two-frame presses. Within a sheet,
observed movement between rows took four to six frames.

#### Guide and Options

The Guide uses the same four categories and 467 topics per language.
The five content archives were byte-identical to those in the previous
build. All 2,926 pages and 10,226 lines fit the measured text area.
The article border now uses the saved native message frame. Its
two left tiles and three right tiles leave a four-pixel margin on
each side of the screen. The text area is still 208 pixels wide.

The first Guide test script assumed that Left stopped at frame 1.
The actual menu wraps. Nineteen presses of Left from 1 select 2.
The styles were one step ahead of the image labels.
The displayed values, preview and original tile data were
used to verify the actual order, 2 through 20, then 1 and back to 2.
All 20 styles appeared in every language.

A corrected Italian run started at frame 1, pressed Left and Right,
then visited 1 through 20 and returned to 1. It passed 26 comparisons
across 35 captures in 17,430 emulated frames. The 20 article images
were distinct. Each matched the earlier capture of its actual style
pixel for pixel. Text stayed fixed and the last image matched the
first. The original inputs and the test save stayed unchanged.

A separate Italian test read zero from the display offset registers.
The core accepts writes to them and does not return the scroll offset
on a CPU read. Matching all opaque border pixels in six captures gave
one exact match among 289 translations for each image, at four pixels
left and zero vertical offset. Red and frame 20 survived a normal
in-game save and a cold Continue. The 256 × 192 Guide article was
identical before and after the restart.

Eleven video runs passed 291 checks across 391 captures. The 112
article captures in the paired runs kept the title and counter in
place. The paper and text shifted four pixels left together. Of 453
paired timings, two in German changed from seven frames to five for
the first visible change and from eleven to nine for the stable
screen. All other timings and the 104 groups of sound events agreed
with the four-sheet build.

The five menu colors worked in both directions. The in-game version
was the same on each of the three sheets. The five frame tests covered
100 distinct style and language pairs in the Guide, the preview and
the Y help window. Each article border was checked against the
corresponding 132 tiles. The value 20 survived a normal save and
cold restart in all five languages and appeared in the field dialog.
All 440 images in the separate Options frame tests matched the
previous build.

#### PC Boxes

The Italian Move Pokémon test repeated the occupied and empty cell
moves, plus Left and Right on the name of Box 18. The first cursor
pixel appeared two frames after selection in both cell tests, down
from seven for the occupied slot in the earlier unmodified PC.
The occupied slot updated its panel at frame five. Input resumed at
frame seven on the occupied slot and four on the empty slot.
The game accepted one selection sound per move, at frame six and
frame zero respectively.

| Direction on Box 18 | First LCD change, both builds | Earlier return to input | Current return to input |
|---|---:|---:|---:|
| Left to Box 17 | 8 | 31 | 19 |
| Right to Box 1 | 9 | 32 | 20 |

The Box change test counts from the directional press. Both changes
selected the new Box and requested one sound at frame two. The final
screens matched the reference. The six party members, all 540 Box
slots and the raw save stayed byte-identical while browsing.

#### Response and sounds

A separate five-language Options run passed 125 comparisons on
180 captures. Against the previous layout, 20 captures per language
were identical. In the other 16, changes were confined to the rows
affected by combining the last two sheets. The second sheet's cursor
responded in four frames in German, English and Spanish and five in
French and Italian.

The matched Italian comparison used the same inputs and interpreter.
Entry includes the fade. Two presses of Down were held for two frames
each with a 40-frame gap. The following times count emulated frames
from each press.

| Build | Options settled | Down 1 | Down 2 | Guide settled | Guide Down | Guide Down settled |
|---|---:|---:|---:|---:|---:|---:|
| HeartGold USA | 57 | 3 | 3 | — | — | — |
| Earlier Challenge build, IT | 69 | 7 | 10 | 81 | 7 | 7 |
| Three-sheet build, IT | 64 | 4 | 4 | 74 | 4 | 6 |

The rapid-input test passed 26 comparisons for 45 presses. A further
20 comparisons covered 57 presses, including Down immediately after R
and delays of one to six frames. The last visible row and color matched
the slower control. A separate Italian run observed 35 accepted sound
requests in 34 windows. These included sound 1562 on Apply and 2368 on
clean exit. The tests measure when the game requests the sound. They
cannot determine device speaker latency.

#### Save continuity

Seven cases passed across 19 emulator processes. In each language, an
existing save continued normally. Both Standard and Challenge results
survived an in-game SAVE and a cold Continue. Discarding changes kept
the stored settings. The color field remained zero in the 65 valid
save banks examined here. The separate Italian Red test above exercised
a nonzero color.

Both Italian catch tests began with six party members and expanded Bag
storage. Graveler arrived in Box 18, slot 13. The stored Pokémon was
byte-identical at deposit, on disk and after a cold restart. Its IVs
were 12/30/19/13/6/19 in Standard and 31 in every stat in Challenge.
Both had zero EVs. All 12 output saves and the two stored Pokémon matched
the four-sheet reference exactly. Original fixtures were preserved.

These results apply to the tested copies on the Mac. This build still
needs the separate device test before publication.

#### Reproducible direct patches

The [native Options build](../../sgp131/rules137/options_hg/) reproduced
all five tested games byte for byte. The Italian build also verified
the C++17 battle modules against the C11 build. Each patch below was
decoded with xdelta3 and the pinned RomPatcher.js revision and checked
against the corresponding image above. These results identify test
patches. The distribution manifests still describe an earlier build.

| Target | Source | Delta bytes | SHA-256 of the delta |
|---|---|---:|---|
| DE | HeartGold USA Rev. 0 | 9247726 | `c92112fc68e4ff47289a6a6f6a3a96c103c3a6441c9648053d9136dd807c8edf` |
| DE | 1.3.6 DE | 186310 | `24d7ef94b1df54d06380c89d3032d51fdf681d52db3bff28c919941e9820c233` |
| EN | HeartGold USA Rev. 0 | 5453491 | `d0fbd7cb7f265d20da40c5aa2688c91d41f4924a933025d6f6f1a8cebdfdbc0a` |
| EN | 1.3.6 EN | 186230 | `7da4bda863f7db6fe27dc2e81210f9f85352e2a8fabe02e9c64ac595d0c52948` |
| ES | HeartGold USA Rev. 0 | 8862355 | `3c027a94c218f9288e08aa4ba51767503e14381154200165947d0dac57d61e8a` |
| ES | 1.3.6 ES | 186164 | `0302b72ca350a734d91759d2850ee6bf61ec201c2b77e4cf44d027033569182e` |
| FR | HeartGold USA Rev. 0 | 8902262 | `2b5de017e7389009c148754e29ff30daf584a0237dcd2183c67840d806c5fc9b` |
| FR | 1.3.6 FR | 186083 | `0dfacb5a539e5472932e3046eece0523c5a551bf8c5a75309952de2bd2c780ab` |
| IT | HeartGold USA Rev. 0 | 15270506 | `9aecbd671ed5af55ba425c33baead9e5c746b203dbd64de2dbaadf48e0b62451` |
| IT | 1.3.6 IT | 186072 | `a0218d0582d26a88d0a8321210147d9affa5db3c8c2d4a327504de68d280487d` |

All 31 distributed cheat definitions passed static comparison on the
Italian build. Of 519 entries in a larger test catalog, 509 passed.
Ten entries refer to locations reused by the Options overlay.
A separate comparison against the earlier Italian Challenge build
gave the same exceptions. These checks cover addresses and the data
at the checked locations. They do not measure each cheat during play.

## Earlier build with four Options sheets

### Shared Options and Guide layout

The [builder](../../sgp131/rules137/options_hg/) starts from the published
1.3.6 in the selected language. It includes the Challenge rules, automatic
field model loading and the PC changes. The five images tested on the
Mac have these identities. The sections below on earlier revisions refer to their own
builds. The version label alone cannot distinguish them.

| Language | Bytes | SHA-256 |
|---|---:|---|
| DE | 162932492 | `445c9bef89ce47c47ac1b197f1ebb532d0048c4440d814e6debe350a342b126d` |
| EN | 152786844 | `6b5f2459e95ad92e33db69129fe0934956536b83d69d51f82bf793eed3742a4e` |
| ES | 162490072 | `09be51a372dd6cda738d0c971e56de62bef0da3a43b7f6c4506c92dca47f6f5e` |
| FR | 162560728 | `158aab1afbf8f5ca4774031078c8414c5daecec4a9ac96babd5ba92bace888c5` |
| IT | 159029760 | `20cf2259382dbf5b7e4e659a0f86168357583574d611626a2afac00775706251` |

### Guide

Eleven navigation and layout runs produced 386 screen captures and
passed 276 comparisons. At 256 × 192, the category list has four
24-pixel rows with 48 pixels above and below. The centers of the
selection border and arrow line up at y = 60, 84, 108 and 132. Topic
lists show five rows. Articles keep the category tab, title strip and
page count. Tests covered a link, returning to the same entry, both
ends of the list and repeated presses. The old command bar is gone.

The previous Guide comparison used the earlier build with a Characters
setting. Of 220 paired navigation intervals with a stable result on
both builds, 146 settled sooner, 19 took the same time and 55 took
longer. Changes ranged from five frames sooner to three frames later.
The second rapid page turn took 12–14 frames across the tested starting
phases, compared with 10–17 before. In the first Italian timing run it
took 13 frames, up from 10.

The builder checked the Guide inside each final image against its
language ID, archive bounds and font. It measured all 2,926 pages
and 10,226 lines, including linked articles. Some lines use all
208 pixels. Each locale has 467 topics. The longest category name
used 101 of 136 pixels in the tab. Page counters used at most 42 of
56 pixels. These counts describe the complete layout check. The
screen captures above cover selected pages.

| Language | Pages | Lines | Widest topic, px | Widest article line, px |
|---|---:|---:|---:|---:|
| DE | 592 | 2,055 | 181 | 208 |
| EN | 571 | 1,924 | 145 | 208 |
| ES | 582 | 2,047 | 192 | 208 |
| FR | 603 | 2,154 | 188 | 208 |
| IT | 578 | 2,046 | 145 | 208 |

The layout reader initially expected the English language ID on every
image. It now checks the declared language against the corresponding
ID and rejects a different language in all five test cases.

### Menu color and version

All four Options sheets displayed the same `SGP v1.3.7` text in all five
languages. The number comes from the build version. Left and Right
cycled through all five colors in both directions. Each color also
appeared in the Guide. Returning to Blue restored the first color
sample. Article text and the paper background were unchanged.

An earlier candidate closed the menu on Green. The renderer now uses
the same limit as the controller. An intermediate Guide omitted one
shade where the label and arrow meet. All three background shades
were visible on the final lists. One four-language test reader used
the wrong log name. Repeating the four runs with the correct filenames
preserved the input sequences and verified the results.

In Italian, canceling the save question kept the draft. Choosing No
kept the original Blue and frame 1. Applying Red and frame 20, saving
in the field and continuing in a new process restored both settings.
The Guide matched the capture taken before saving. The stored color
changed from zero to `0xC964` in the two alignment bytes after native
Options. Unknown values remain read-only. The old field-loading
preference is separate and stays intact.

The Options planner exercised 231,150 layouts per language. The longest
help line used 189 of 192 pixels. The largest pool used 402 of 416 bytes.
A separate Italian test confirmed 57 key presses and 20 visual comparisons,
including Down immediately after R and again after delays of one to six
frames. Rapid color and sheet changes reached the same final state as
the slower controls.

Each language showed 20 distinct message frames both in the preview
and in the Y dialog. A normal SAVE and cold Continue restored frame 20
in a field dialog. All 480 PlaySE requests in the frame tests matched
the earlier automatic-loading build. The only screen differences in
these tests were within the version label area.

### Response and sounds

The same Mac interpreter and input sequence ran on the earlier Challenge
build and the new game. The two Down presses were held for two frames
each with a 40-frame gap. Entry includes the fade. Times below are DS
frames from the start of the command. The first cursor response and
the last screen change are separate measurements.

| Game | Options settled | Down 1 | Down 2 | Guide settled | Guide Down | Guide Down settled |
|---|---:|---:|---:|---:|---:|---:|
| HeartGold USA | 57 | 3 | 3 | — | — | — |
| Earlier Challenge build, IT | 69 | 7 | 10 | 81 | 7 | 7 |
| Shared layout, IT | 64 | 4 | 4 | 74 | 4 | 6 |

The separate rapid-input run confirmed 45 presses and passed 26
comparisons. Its first-change and stable-frame results agreed with
the earlier build with a Characters setting. A five-language run
checked 180 screen captures and passed 125 comparisons. The first
Italian test still expected the former tab labels to differ. The
revised check compares the sheet contents and checks the common
version separately. The same 36 Italian images were reproduced.

All 35 Options sound requests in 34 Italian action windows succeeded,
including sound 1562 on Apply and 2368 on clean exit. The Guide passed
104 groups across the five languages. All 117 requests matched the
expected sequence and returned in the frame of the call. Compared with
the earlier Guide, 52 requests kept their timing, 37 occurred one frame
sooner and 28 one frame later. The first audio test imported a different
test plan and a second stopped before compilation. A separate complete
run supplied these measurements. Physical input, display and speaker
latency remain unmeasured.

### PC Boxes

In the Italian Move Pokémon test, the cursor began moving two frames
after the target changed on both an occupied and an empty slot. The
occupied slot showed its panel at frame five. The game accepted one
selection sound at frame six on the occupied slot and at frame zero
on the empty slot. Input resumed at frames seven and four respectively.
The final screens matched the earlier Box test. All six party members,
540 Box slots and the raw save stayed byte-identical.

### Save continuity on the four-sheet build

Seven tests used 19 separate emulator processes on the Mac. In each
language, the game continued from an earlier save, wrote the Standard
and Challenge saves, and reopened the data in a new process. Discarding
an edit preserved the previous choices. The two Italian capture tests
started with a full party and expanded Bag storage. Graveler reached
Box 18, slot 13 with the same stored data immediately after capture,
on disk and after a cold Continue. Its IVs were 12/30/19/13/6/19 in
Standard and 31 in all six stats in Challenge. Both had zero EVs.

All 12 output saves and both captured Pokémon matched the previous
color build byte for byte. Original fixtures were preserved. These
tests cover the specified saves and do not establish device compatibility.

### Verified direct patches

The builder reproduced all five images byte for byte. The Italian build
also checked the C++17 battle modules against the C11 build. Applying
each delta with xdelta3 and with RomPatcher.js at the pinned revision
gave the corresponding image above.

| Target | Source | Delta bytes | SHA-256 of the delta |
|---|---|---:|---|
| DE | HeartGold USA Rev. 0 | 9247534 | `4b87f8b88f3eabadb649c2df092ca9969c93de332dbb87820c579a37bf80437a` |
| DE | 1.3.6 DE | 186081 | `b8933283f02caec506daa0d7e4b7d3245d27a5b99011781cd5b3f20158e9d804` |
| EN | HeartGold USA Rev. 0 | 5453283 | `fc3a5316d67b3d3809c96559c034f0af8f137dcd5e67259d2a4a36cfe15bf6bb` |
| EN | 1.3.6 EN | 185987 | `dba3ee591ad37c8143d98ffed3836e3a2d9fe7fdd6d965ed70be1f676d5014f3` |
| ES | HeartGold USA Rev. 0 | 8862157 | `a999cd5047e855034c1ff41cb4e2dd89476dbbbcd88dfd3c276746bdf998f0fc` |
| ES | 1.3.6 ES | 185935 | `9bd734d20155c5a4ac9bcb84108c16561145d251f988504a12858ec152b630a3` |
| FR | HeartGold USA Rev. 0 | 8902073 | `ad214b94c974be6a02672b81e39c11621175422852cdb696f046995ba74f11ae` |
| FR | 1.3.6 FR | 185865 | `4c6ad8ec34830738cec677e318aec6bfceb03a981b8c619fa3db26c2d31933be` |
| IT | HeartGold USA Rev. 0 | 15270323 | `d9eb0c4b67a4f36619c35a10c94f07bb540507416077ebe801f1d64672398711` |
| IT | 1.3.6 IT | 185844 | `e880752cca5e402ccc85b22d8b369bea84db1f0fb8ca9074661038ca6e5b1b23` |

All 31 distributed cheat definitions passed the static comparison.
This test cannot verify the effect of every code in play. The release
ZIP, full historical update matrix and manuals still need validation
against the final release targets. This test build excludes the
experimental 60 FPS and widescreen changes.

## Earlier build with automatic character loading

### Options, Guide and PC Boxes

The [builder](../../sgp131/rules137/options_hg/) checks the full game at
each step. It starts with the published 1.3.6 in the requested language,
builds the 1.3.7 Challenge stage, replaces the two scenes in overlay 54,
applies the PC Box changes to overlay 14 and its resident routines,
checks the Guide labels and installs the updated field model loader.
The five output images have these identities. The earlier hashes below
describe their own separate tests.

| Language | Bytes | SHA-256 |
|---|---:|---|
| DE | 162932492 | `68e362076cade90381da7441e5957c13f2014da0739f5ffaa44217c5b98478b0` |
| EN | 152786844 | `068c0c9f7cefe1a75e3aac07dce3ad2fa17fa98a1d24501495331a60ade081d4` |
| ES | 162490072 | `eb8e3b3118ff3a5a34b68799072a60e4b3722d080e82b5235fafd67035d4d908` |
| FR | 162560728 | `580ff74e59d7323e4899af91ccee271730de86d0e3a0551a4eb0c1b6263327f2` |
| IT | 159029760 | `03bea02f3b59648a679538ed7534b82f1523ec71b8b0d52cead3c3a4d1140462` |

### Rebuild and direct patches

The source builder reproduced each test image byte for byte from the
matching published 1.3.6. On the Italian path the C11 and C++17 battle
modules were also compared. Each direct xdelta was applied with xdelta3
and the pinned RomPatcher.js decoder. Both returned the full image
listed above. The matrix here covers two sources per language. The
historical updater and the release ZIP still require their own checks.

| Target | Source | Delta bytes | SHA-256 of the delta |
|---|---|---:|---|
| DE | HeartGold USA Rev. 0 | 9248269 | `867f389f7f16118804106b9793dbb2027aa9548d584b446614eae31a553c12a7` |
| DE | 1.3.6 DE | 186802 | `f1023f79e0a433433377afbb6d5a9764619fe1b036f439daaa11688c08d4dcc4` |
| EN | HeartGold USA Rev. 0 | 5454002 | `7314423838d56e6deb05cdce83ce296bffe392263e2101b4f4f8077fdfb80f5e` |
| EN | 1.3.6 EN | 186754 | `2d73a949eafeeec948db420108a3a91739b9d6623ebb4cf8ef2fccef06ecb9ff` |
| ES | HeartGold USA Rev. 0 | 8862874 | `924d8f6ee225d42d5209f7ab187588ca2cadce9e521a8ecabb57ee4ba2151fd4` |
| ES | 1.3.6 ES | 186716 | `7ef5d72f04cbf1e0bc253083ab5b81bf14cf2d78adeb4f81b21a15d57f6f1748` |
| FR | HeartGold USA Rev. 0 | 8902793 | `a5149afc170876beb7b416828402eba4021573419262d3db0a9a8e7a74a65bb1` |
| FR | 1.3.6 FR | 186565 | `3ac003458a364604863374a0ef56b7b0eadecef56f05b1a31b46c1846a1dc7e6` |
| IT | HeartGold USA Rev. 0 | 15271031 | `ba3d866e77d23d22ee8b869760465ecebc321964ffb2b924a08a591e61a9a9e5` |
| IT | 1.3.6 IT | 186655 | `02081fe2745f2c2f3711a076df1a3ba54d4fef654453d289c77a47b3691441b9` |

### Automatic field loading

The game spreads new character models over successive updates to reduce
work at map boundaries. Some characters may first appear a few frames
later. The change leaves the field clock, walking speed and battle
animation setting alone. It does not enable 60 FPS or widescreen.

The [loader](../../sgp131/rules137/options_hg/npc_always.py) reuses the
existing task, Thumb entry point and queue. In a direct ARM946E-S check
of all five built games, the limit was one for both values of the old
setting on a valid load. A save without Plus data also used one. Rejected
loads or a missing guard restored the original limit. The check covered
limits of ten and four and verified that the old preference stayed intact.

On the previous Italian build, toggling Characters in a running field
scene changed the actual queue limit from one to ten, back to one and
then to ten. The game saved with the old preference off. A fresh process
using that same file on this build reported a valid load, the same zero
preference and a queue limit of one before opening Options and after
leaving with B. The save file was byte-identical after Continue and
menu use. These checks cover loading behavior, not a frame-rate guarantee.

### The Plus page

The old slot remains reserved in the save. The controller skips it in
both directions. The Plus page has five rows. Two earlier attempts
failed on the page height and the background map register. The final
build recognizes the five-row map and rejects the adjacent register.

The interpreter ran 25 visual comparisons per language and recorded 180
screens in total. In each language the last three Down presses selected
Connection, Walk speed and the first rule. Up returned to Walk speed.
The first visible response took four DS frames in DE, EN, ES and IT
and five in FR. Of the 33 images per language shared with the earlier
build, four changed on the Plus page, including its help pages. The only
other changes were the field menu labels in DE and ES.

The layout check exercised 218,310 combinations per language. The longest
help line used 189 of 192 pixels. The two-line help text, confirmation
and page labels were reviewed at native resolution in each language.

### Response in the Italian game

The same Mac interpreter, synthetic save and clock were used for all
three versions. The input was held for two frames, with 40 idle frames
between Down presses. The table gives DS frames from the start of the
input. Entry includes the fade. The last visible change marks the end
of entry. The Down columns show the first visible cursor change.

| Game | Options settled | Down 1 | Down 2 | Guide settled | Guide Down |
|---|---:|---:|---:|---:|---:|
| HeartGold USA | 57 | 3 | 3 | — | — |
| Earlier Challenge build | 69 | 7 | 10 | 81 | 7 |
| Automatic loading | 64 | 4 | 4 | 75 | 5 |

The Guide cursor finished moving at frame 7 and the Bag control settled
at 53. Page changes in the spaced input test took 12 frames going
forward and 13 going back. The two axes and both directions passed the
background motion checks. With one idle frame between taps, the second
page turn finished one frame later than on the preceding build. The
rapid input test recorded 45 presses and passed all 26 comparisons.
All 30 final images in that test matched the preceding build.

All 35 PlaySE requests across 34 action windows succeeded in the frame
of the call, including 1562 on Apply and 2368 on clean exit. These are
game events. Display and speaker latency on hardware remain unmeasured.

### Save compatibility

Seven cases ran in 19 separate processes. Each language used a previous
save without Plus settings, an ordinary in-game save, a change to Challenge,
a warm return, a cold restart and a check of the discard path. Two more
Italian tests used a full party and an expanded Bag. Both sent a caught
Graveler to Box 18, slot 13. After a cold restart the stored Pokémon
matched the capture. The IVs were 12/30/19/13/6/19 in Standard and all
31 in Challenge, with zero EVs in both cases.

### Save recheck and message frames

Eleven of the twelve files were byte-identical to the earlier run. The
Italian Challenge case differed in 16 bytes. Three more runs isolated
two movement-state bytes for map objects 2 and 3. The other fourteen
bytes belonged to integrity checks. Player position, play time, team,
Boxes, Day Care, Bag and Plus settings agreed. The check did not establish
why those two map objects differed.

All five languages showed twenty distinct message frames both in the
preview and in the Y dialog. The twentieth frame persisted through SAVE
and Continue in a new process and appeared in the field dialog. All
440 captures matched the earlier references. Of the 480 sound calls, 11
in the German warm run moved by one frame, nine later and two earlier.
The order, sound IDs and return values were unchanged. The Italian
upgrade from the previous test ROM passed the same strict checks on 509
of the 519 local cheats, including the four active ones. Ten inactive
entries refer to locations reused by overlay 54.

## Earlier build with a Characters setting

The following measurements and hashes belong to the preceding build.
It still allowed the player to turn off progressive character loading.

| Language | Bytes | SHA-256 |
|---|---:|---|
| DE | 162932492 | `a8bf499992e396178e7e55544588c3d77a19324c4bc2fcea6e205be85852ac23` |
| EN | 152786844 | `eda7409be7c3c1872762f6bc3026188dec98e9f95746bd5552080285af99b83f` |
| ES | 162490072 | `47da65d93a629ac0ba5ae0273236a290ff963a5a19ef79db55e3c45acec8c29c` |
| FR | 162560728 | `622976b867c5e59d3da89df72cb2e68f09b0eb65c1d5397995822e29dfe4aa74` |
| IT | 159029760 | `f4ac8fb439419e71aa30c1f1ccd84e441f1323adf4e7397368165b2a0450acc6` |

### Patches for the preceding build

The source builder reproduced each test image byte for byte from the
matching published 1.3.6. On the Italian path the C11 and C++17 battle
modules were also compared. Each direct xdelta was applied with xdelta3
and the pinned RomPatcher.js decoder. Both returned the full image
listed above. The matrix here covers two sources per language. The
historical updater and the release ZIP still require their own checks.

| Target | Source | Delta bytes | SHA-256 of the delta |
|---|---|---:|---|
| DE | HeartGold USA Rev. 0 | 9248252 | `a5369bf47e54ad73edc588c1697bddadf610037cb395a56bbd51931b6a6582e9` |
| DE | 1.3.6 DE | 186753 | `b54f3ff3dfc117d0579ed3dbd49d1bedf57176dbbb327cfee38458dd1924e72c` |
| EN | HeartGold USA Rev. 0 | 5454003 | `693c32d8343c33c7ba7b9f41ec1cede305f75bff0be4769442298e23d015578f` |
| EN | 1.3.6 EN | 186551 | `fc620f1b8bfacd54e65103069a739d8c4f306d8a16f7cfece90348458bef37b1` |
| ES | HeartGold USA Rev. 0 | 8862838 | `01e4fcd189958d151f5874df378ed86d86a75d3452cac570eb87b446ea7dc2d5` |
| ES | 1.3.6 ES | 186530 | `f271267e6929f36784e736bbc53d5403f32b79abada65987dec7a0eb25c8b451` |
| FR | HeartGold USA Rev. 0 | 8902782 | `c9f034ebd8fe77869bcb15c7286421855b467236a5dce4c46ff29ba116314bcc` |
| FR | 1.3.6 FR | 186520 | `8aea96efe9fafc0e7f2506b46c76062dc1022f6fa6a06b7ce320c526d3f38cb9` |
| IT | HeartGold USA Rev. 0 | 15271122 | `d3e32b1fab2467f4d15701f89ce1c94e81d7775fd15bb78d1fa3480438ff73cf` |
| IT | 1.3.6 IT | 186578 | `980b34256dbab8d1df055fc578dff43d08be551b98a1b274fef267d0c51a96fb` |

### Visible response and controls

The Mac interpreter ran the Italian input route with the same renderer,
save copy and fixed clock used for the previous measurements. The table
reports emulated frames from the start of the input. The first change on
entry includes the fade. A settled list means the last visible change.
Each Down press lasts two frames, with 40 idle frames between presses.

| Game | First change | Options settled | First Down | Second Down | Guide settled | Guide Down, first change |
|---|---:|---:|---:|---:|---:|---:|
| HeartGold USA | 3 | 57 | 3 | 3 | — | — |
| Challenge IT | 6 | 69 | 7 | 10 | 81 | 7 |
| Options, Guide and PC Boxes IT | 6 | 64 | 4 | 4 | 75 | 5 |

The Guide selection settled at frame 7. The Bag control stayed at 53.
The Options sheet started moving in 4 frames going forward and 5 going
back, and stopped at 12 and 13 on both axes. With just one idle frame
between two Down presses, the selection reached row three. The first
accepted Down in the entry sweep was at frame 65. The rapid Options
route passed 26 image comparisons for 45 inputs. The Guide passed 20
comparisons and another 33 with shifted input timing. These measurements
exclude the physical controller, Android scheduling and panel refresh.
In the rapid sequence, the second Guide page settled in 10 frames at
the original input timing and 15 with either of two one-frame shifts.
All 72 Guide captures matched the first Box build.

The other four languages used a separate Guide test with 89 button
or touch inputs each. All 108 image comparisons and 92 groups of sound
checks passed. The first accepted Down in the two-frame sweep was at
80 frames from touch start in all four languages. The sweep included
the four frames of contact and skipped frame 79.

| Guide in the game | Entry settled | Page 2, slow | Page 2, rapid | Rapid with a one-frame shift at entry or before Down |
|---|---:|---:|---:|---:|
| English, German | 76 | 10 | 15 | 10 |
| Spanish, French | 76 | 10 | 17 | 10 |

These runs covered the training index and Day Care article. The
Spanish and German field menu icons still read GUIDE while the open
Guide uses GUÍA and RATGEBER. Some older English pages spell Pokémon
without the accent.

### Text, frames and sound

Each language passed 22 comparisons on the emulator, including page
boundaries, draft changes, help and the confirmation window. Each run
produced 33 screen captures. The text checks used the actual game font
metrics and exercised 230,646 layouts per language. The widest help line
used 189 of 192 pixels. The smallest remaining spaces were 416 bytes in
memory and 812 in the compressed slot for overlay 54.

All five languages showed 20 distinct message frames, both in the
lower-screen preview and around the help window. The same frame number
gave identical preview pixels and border patterns across languages.
Choosing No restored frame 1. After applying frame 20, saving in the field and
choosing Continue in a fresh process, frame 20 appeared in the game's
own dialog. In all five runs the save generation advanced from 1 to 2,
the Options word changed from `0001` to `4C01` and the previous save
slot stayed intact. Each 524,288-byte file matched its own cold read.
Recorded play time differed by one second across languages. All 96
sound requests per language matched in sequence and succeeded.

Compared with the first Box build, all 88 Italian message-frame
captures and all 33 extended Options captures matched. So did the
input timings, native sound requests and raw save.

All 35 expected calls to the native sound service succeeded in 34
Options test windows. The trace distinguishes selection, apply and
cancel. It checks silent boundaries as well. The Guide passed 12 groups
of sound checks, including rapid page changes and three successive
exits. This verifies the game's requests and return values. Physical
audio latency remains unmeasured.

The Italian static comparison with 1.3.6 passed for 509 of 519 local cheat
entries, including the four active ones. Ten inactive entries still need
an overlay-specific runtime check. The distributed set of 31 entries
passed its checks. Static guard comparisons cannot establish every effect
of a cheat during play. These game images have no experimental frame
interpolation or widescreen renderer.

### Save and capture checks

Each of the five games loaded a legacy save without Plus or extended
Bag records. The Standard result matched the corresponding 1.3.6
reference byte for byte. Challenge applied during play and remained
selected after saving and starting a fresh process. Declining a later
change kept the saved data intact. The game created the expected Plus
and expanded Bag records.

The Italian game also ran two captures with a full party and expanded
Bag. Both caught Graveler and used one Master Ball, leaving 998. The
party remained intact. The stored Pokémon appeared in Box 18, slot 13
using the numbering shown to players. It had zero EVs, with IVs of
12/30/19/13/6/19 in Standard and six 31s in Challenge. In each mode,
its complete stored record matched in memory, in the raw save and after
a cold Continue. Both save files matched their respective results from
the earlier Options build. These checks cover the tested save copies.

### PC Box input

The Italian game ran the same 24 Move Pokémon cases as the earlier
Options-only build. The table counts emulated frames from pressing the
direction until normal input was observed again on the individual moves.

| Action | Options only | First Box build | Early cursor |
|---|---:|---:|---:|
| Grid, empty destination | 8 | 6 | 6 |
| Grid, occupied destination | 13 | 11 | 10 |
| Previous Box from the Box name | 31 | 19 | 19 |
| Next Box from the Box name | 32 | 20 | 20 |

The early cursor build ended on the same two screens as the Options-only
build in 21 cases. All three differences came from accepting a second
direction previously missed. Compared to the first Box build, the only
new destination came from pressing at frames 2 and 11. The second press
moved the cursor one more slot. At frame 8 the second press was still too
early. All 24 scenarios ended in the normal input state. A wait that
begins and ends between samples has no separately measurable return time.

The test included leaving the PC, visiting the party and returning to the
PC. The six party records, 540 Box slots (112 occupied) and entire raw
save were unchanged after browsing.

Six separate comparisons of the same move from the first slot to the
second used two input timings, a full Box and an empty Box. The game
selected the destination in one or two frames. The first visible cursor
change followed selection by two frames in both Boxes. On the first Box
build it had taken seven frames when the destination held a Pokémon.
The occupied slot's information panel still began changing five frames
after selection. The panel could still show the previous Pokémon for
three frames after the cursor started to move. Both screens matched
the previous build at rest on all six trials.

Two sound traces recorded one successful native selection request
per move (ID 1500). On an empty slot it came at selection. On an
occupied slot it came six frames later, after the panel started
changing. This preserves the game's ordering.

### First Box build

These were the targets before the cursor could move during the panel
redraw. They provide the timing comparison above. The early cursor build
uses the same Options and Guide scenes and the same save format.
In this earlier test, 87 of 88 Italian frame captures matched the
preceding build. The animated arrow in the field confirmation window
was four pixels higher in the remaining capture.

| Language | Bytes | SHA-256 |
|---|---:|---|
| DE | 162932492 | `1f2b3fd0c25fe7754356974eb865dea8159714a9b08588a5f1fecd892b52978a` |
| EN | 152786844 | `026a8b3ae3a9887c09c01e67d63327e7eac3fa1f7c8e1f2cbbc627d24127feae` |
| ES | 162490072 | `e277f7085e1ad6f6d93885b6b9919275c9aaa4f7a4def070777a014041056330` |
| FR | 162560728 | `9641a7719d13637f1773f986e1d4191455765f74efb3c8c059ae6cb01507bc32` |
| IT | 159029760 | `803404e3c28842783b504b6783d5738d02b16cdc15b184de588c744a5a2c92b5` |

#### Direct patches for the first Box build

| Target | Source | Delta bytes | SHA-256 of the delta |
|---|---|---:|---|
| DE | HeartGold USA Rev. 0 | 9248061 | `bdf2f94f64aaf762bbbf779a6f3bec7a5bae9286b96c6290b78065fe97bdf86f` |
| DE | 1.3.6 DE | 186561 | `7a1104ca710641029ddbe9ca5c3bb09bf4d65fcc6ac984f517baea793e455a7e` |
| EN | HeartGold USA Rev. 0 | 5453812 | `de2bc65d9412d75e8a096658f11f717381b3e4cf0eb679ef078900b6b1731fa7` |
| EN | 1.3.6 EN | 186359 | `ced6241e8c042e65b28127e9b949e92dfde03bf58393e685ea4f08cc347a3e7a` |
| ES | HeartGold USA Rev. 0 | 8862647 | `f8fbf8cfef058b76c89e997e5c1f1f25288af2883654e39aa35be5312c0d65ed` |
| ES | 1.3.6 ES | 186338 | `e4f54efe3a329ccc5c91122b34c2433c6189cad48172517c6442658d93c95e3d` |
| FR | HeartGold USA Rev. 0 | 8902591 | `6d3abfedd684b8571dfa05e4fbb31f92d075c6169ab97a78cff83a2f38c485d5` |
| FR | 1.3.6 FR | 186328 | `e9c55e65b5163813b581329eb37944053ad555ee75fa79264d8c0fb6b451f5a4` |
| IT | HeartGold USA Rev. 0 | 15270931 | `22c9ec3050991b684aa742f4c64d1e291fe53f064a4c9c87a8d770812bb3e0eb` |
| IT | 1.3.6 IT | 186386 | `b6068956f5f7957baf57457ba3364b0c048c432a75082ef17a9d651ae6cbc43d` |

## Earlier Options-only build

The [Options builder](../../sgp131/rules137/options_hg/) starts with the
published 1.3.6 game in each language, reconstructs the base and Challenge
stages and verifies the replacement for overlay 54. The Options code reads
the game's own tiles, palettes, cursor, frames and font. It calls the native
sound service. The sheet transitions, contextual help and controls are new
code. The two build paths, applying the changes in sequence and composing
the changes to the base image, produced identical game files. They have
the same 1.3.7 labels as their predecessors.

| Language | Bytes | SHA-256 of the game with the new Options |
|---|---:|---|
| DE | 162932492 | `3bd149d3f262e3e6a06787107b3a0150fc36403ea0fa3fcadebb3f42815087fc` |
| EN | 152786844 | `83218ae52cdf8143520fafaacf745e8b806fa2e1aeaf271d9ecf68953481ba18` |
| ES | 162490072 | `762d223927612110ab1edf2c7e7e40a2786ce5344508e356ddad2ed4e8087f5e` |
| FR | 162560728 | `19ee13e973d1ee43ac098ccc2815e4c5401db602624a91150f8e67803b72a30a` |
| IT | 159029760 | `c43123731d1a770121d7cf90f36dc0a9a7e705429f8fc635ca27b731f08ca879` |

### Options timing and input

The Mac interpreter used a fixed clock, the software renderer and the
same test save for each run. Counts are emulated frames from the start
of a four-frame touch on Options or a two-frame Down press. The first
screen change includes the fade. The last visible change marks the end
of the transition. The two separate Down presses had 40 idle frames
between them. The Game Card reference is HeartGold USA. Its list is on
the lower LCD. Plus uses the upper LCD.

| Build | First change | Stable list | First Down | Second Down |
|---|---:|---:|---:|---:|
| HeartGold USA | 3 | 57 | 3 | 3 |
| Challenge IT | 6 | 69 | 7 | 10 |
| New Options IT | 6 | 66 | 4 | 4 |

With one idle frame between the presses, the new list reached the third
row. Both references stopped on the second row. On entry, Down at offset
66 left the selection unchanged and Down at 67 moved it. The Guide list
settled at 81, its next Down at 7 and the Bag's lower LCD at 53, unchanged
from Challenge. These timings exclude the controller, display and
audio latency of a handheld.

An intermediate design enabled the cursor and sheet layers in the Guide
as well. Both scenes use a static background on the second screen.
The replacement enables these layers only after Options has installed
its graphics. The first two Guide captures now match Challenge exactly.
The host regression test exercises single and paired backgrounds, display
ownership, failed resource installation, VBlank and teardown with mocked
registers. Restoring the old condition makes the Guide mask check fail.

The emulated Options route passed 22 image comparisons per language
(110 total). It covers all four groups, both page boundaries, contextual
help, Custom and Challenge, returning to a draft, applying changes and
discarding them. The 33 screenshots per language matched the corresponding
Options screens before the Guide fix. On the separate Italian input route,
only the two Guide screenshots changed, both back to the reference.
The emulator's exported save data matched the starting copy after these
navigation tests. The smallest remaining space in the overlay was 2,384
bytes in memory and 2,724 bytes in its compressed slot.

The Italian game ID remains `IPKE DF9E2602`. Against the Italian 1.3.6
reference, 509 of 519 local cheat entries pass the full static comparison.
Ten entries have guards in addresses shared with overlay 54. The eleven
affected comparisons still select the expected code in overlays 1 or
122, with no extra matches in the checked packed or unpacked Options code
and tested transitions. The 31 distributed entries pass the strict
comparison. This check covers the code locations, not every effect in
gameplay. No cheat import or activation change is needed for this test.

### Sound, frames and save continuity on the five Options builds above

The Italian input test observed 35 successful sound requests. A separate
test of the Frame setting recorded 96 successful requests. It checked the
return value of the game's sound service as well as the request ID.
Confirmation after applying a change used 1562, backing out used 2368
and moving through the options used 1500. These observations establish
which sounds the game requested and accepted. Speaker latency and audibility
on a handheld still require a device test.

The Italian test compared the border pixels of all 20 help windows.
All were distinct. Right on 20 wrapped to 1, Left on 1 wrapped to 20
and declining the changes restored 1. After applying 20, saving in the
field and starting the emulator again from the raw save, the menu, help
and field save prompt all used frame 20. The older save slot survived,
the generation advanced from 1 to 2 and the new Options word changed
from `0001` to `4C01`. The two session reads of the 524,288-byte
save matched exactly.

Five older saves, one per language, started without Plus or extended
Bag data. Each Standard save matched its 1.3.6 reference byte for byte.
Each build then applied Challenge, saved the game and reopened it in a
fresh process. The setting persisted and declining a later change
preserved the saved data. These tests included the newly created Plus
and extended Bag records.

The first Italian capture test looked for battle state before entering
the grass and stopped. Repeating the established encounter route with
a full party and extended Bag gave the same results as the earlier
Challenge candidate. The captured Graveler had IVs of 12/30/19/13/6/19
in Standard and 31 in all six stats in Challenge. Both had zero EVs.
The PC received exactly one new entry in the expected slot, the Master
Ball count fell from 999 to 998 and the party remained intact. The
deposited data matched in memory, on disk and after a cold Continue.

The tests in the sections below refer to their named builds.

## Challenge test build

The [Challenge stage](../../sgp131/rules137/challenge/) takes the five
1.3.7 images in the next section as inputs. It leaves the version number
and distribution manifest unchanged. The package and update paths for
the base build still produce the earlier game. Use the digest to tell
the builds apart.

| Game | Bytes | Challenge SHA-256 |
|---|---:|---|
| EN | 152786844 | `ed16cf63255f331b8eb99405ae62fb6609b3982bf16bf8d35b26804c319c63b1` |
| IT | 159029760 | `d2dbcc3e5d62c8199cc9f6fb3a0492c710927dad6196e1dff1bac6491f1a6a91` |
| FR | 162560728 | `ebec13ae833b35b41e7e7ee7c776e1d648a84dd227ea2427e184dbb2f018e19e` |
| ES | 162490072 | `88665345b6505dfcd7ce20aad0dbcbb2bbfbce538f3e3e9c4ba85c7dabd8732b` |
| DE | 162932492 | `c256b722fac5a35409fd243ab4c14141c38276b0c0cf70b8996e08682e7d2883` |

Two builds agreed in all five languages. Checks covered the original
header, the three version labels, calls in overlay 12, the settings
callbacks, the Bag code and a complete reversal to the input bytes.
Overlay 54 occupies 65,312 bytes in memory. Its compressed file grew
from 60,376 to 60,556 bytes. This uses 164 bytes beyond the original
60,392-byte file limit. The test builder verifies the padding and checks
for overlap before extending the file and updating its directory and
checksums. At least 320 bytes remain before the next file in all five
editions. The settings and guide roles passed the loader's configuration,
directory and footer checks on the host. A one-byte collision with
another file and altered padding both stopped the build. These checks
do not exercise file access on hardware. Each edition passed
70,932 settings layouts using its own font. The largest text allocations
in EN, IT, FR, ES and DE were 340, 344, 350, 352 and 344 bytes out of 352.

### ARM9 battle modules

With `--battle-cxx17`, the two ARM946E-S Thumb modules matched the
reference C11 build byte for byte. The primary module used 912 bytes
and the second used 458. The three entry addresses for battle setup,
copying the party back and recalculating stats remained unchanged.
Tests rejected a one-byte difference in either module and a changed
entry address. The Mac build then regenerated all ten direct patches
with the C++17 option, one per language from USA Rev. 0 and one per
language from Plus 1.3.6. Each patch matched the corresponding C11
patch byte for byte. Both decoders reproduced the expected E2 image
for every route. This check covers the battle modules and patch
generation. Display timing depends on the emulator and the scene.

### Experimental ARM9 camera selector

The [separate C++17 command](../../sgp131/rules137/challenge/README.md#experimental-arm9-camera-selector)
reproduced the five experimental clean-US patches byte for byte.
xdelta3 and RomPatcher.js both recovered the intended images. The
selector changes 55 bytes in an existing 84-byte ARM9 slot and keeps
all five literal addresses. Each language passed the same 3,232 calls
per implementation through the two native call sites. These included
both modes on 540 map indices and 48 expected input rejections. An
index check alone cannot establish that a scene is playable.

In the Italian emulation test, the original and rebuilt selectors gave
identical results for 219 deterministic fields over 9,084 updates on
maps 60 and 63. The trial image had SHA-256
`c50bc746bea5111aa1fddb1c90afb2d074a034abef64e64d0a048b6528afde3b`.
The original E2 image and emulator allowlist remain unchanged. The trial
does not validate other maps, widescreen output or frame pacing.

### Direct patches from the original USA game

The [test builder](../../sgp131/rules137/challenge/) compiled each language
from its 1.3.7 base and generated a separate patch for the same unmodified
HeartGold USA Rev. 0 dump. The source was 134,217,728 bytes, SHA-256
`65f02a56842b75aa92d775d56d657a56fe3fa993550b04dc20704ab82d760105`.
Both xdelta3 and RomPatcher.js reproduced the corresponding game above,
first during the build and again from the five files on disk. The source
check and the independent decoder's input check both rejected the earlier
1.3.7 images. These are private build checks. The release ZIPs are unchanged.

### Direct patches from 1.3.6

Each private test patch takes the corresponding
[1.3.6 game](../../distribution/game-1.3.6.json) as input. On the Mac,
xdelta3 and RomPatcher.js each reconstructed the size and SHA-256
listed above for all five languages. The source check and the browser
decoder both rejected the earlier 1.3.7 build as input. The test did
not change the release ZIPs or their update manifests.

### Save and menu checks in all five languages

Each edition ran three separate interpreter processes on copies of
project test saves. The first loaded an older save without Plus data,
used the in-game save command in Default and reproduced the corresponding
1.3.6 output byte for byte. This gave the second process an input with
Plus settings and the expanded Bag. It selected Challenge under Options,
verified that the draft had no effect before confirmation and saved
again. The party, PC, native Bag, expanded slots, existing Plus settings
and location matched across the change. The third loaded the resulting
save, displayed the localized Challenge panel and cancelled an edit.
The saved rule and raw bytes remained unchanged.

The 15 runs covered 113,380 emulator updates. English and Italian used
the same pre-starter fixture. French, Spanish and German used older
language-specific fixtures. The French and Spanish saves had a Pokémon
in the party. The German fixture had an empty party. The acquisition row
included the starter and future catches on the English, Italian and German
saves. It showed only catches on the French and Spanish saves.
These are bounded save checks on project fixtures.
They do not certify every possible combination of prior saves and items.

An additional French test opened an advanced 1.3.6 save on Route 47,
saved in Default and used Continue in a new interpreter process. The
game switched save banks and advanced the generation from 116 to 117.
The five party members, 113 boxed Pokémon, Plus settings and all 108
extra Bag slots matched, including the three occupied slots. Cancelling
an edit after the restart left the saved file unchanged. These two runs
covered 13,228 updates on the French build listed above.

The Italian, English, Spanish and German checks each started with
a separate copy of the same French test save. Each 1.3.6 game saved
it normally before the upgrade. At generation 117 the Italian,
English and Spanish files were identical. The German file differed.
Each corresponding Challenge build loaded its own file, saved to
the opposite bank at generation 118 and reopened it in a new process.
All four kept the party, Boxes, Plus settings and expanded Bag.
Cancelling the edit after Continue left each generation 118 file
unchanged. These twelve processes covered 86,040 updates, including
the four 1.3.6 runs. The five language tests cover one starting
party and inventory.

On the Italian build a new game selected Challenge after Oak's
introduction. Four in-game saves and four cold loads covered the point
before choosing a starter, leaving the lab with Chikorita, switching
back to Custom and finally returning to Default. The acquisition row
changed from the starter and catches to catches alone. Chikorita kept
six perfect IVs, zero EVs and its original identity.

On the Italian test build, two additional runs opened the Guide, read
the entry on IVs, visited the EVs and IVs panel in Options and returned
to the Guide. In both Default and Challenge, the game created fresh
instances of the two roles in overlay 54. The first and last Guide
screens matched exactly. The rules, party and raw save stayed intact.

### Battle checks on the Italian Challenge build

Each row compares Default and Challenge in a local software interpreter
with test saves. Each run included an in-game save and Continue in a
new process. The comparison used the party in battle, the party after
the battle and the records loaded from disk.

| Case | Result |
|---|---|
| Trainer | All six party members and the opposing Rattata used 31 IVs and 0 EVs across all six stats in Challenge. In Default Rattata had 6 IVs in each stat. Both runs awarded Blastoise 52 Exp. Points and used one Surf PP. A reserve Gastly gained two Speed EVs only in Default. |
| Switch | Selecting Raichu moved it ahead of Blastoise in the battle menu. The underlying party kept its order. Each earned 31 Exp. Points. Only Raichu spent a Surf PP. It lost one HP in Default and three in Challenge. Gastly gained two Speed EVs in Default. No party member gained EVs in Challenge. |
| Level up | Blastoise started one Exp. Point below level 55 at 83/163 HP. Both runs ended at 86/166 HP. The original IVs and 510 EVs survived the level change. |
| Wild battle | Defeating Graveler awarded Blastoise 561 Exp. Points. Blastoise and Gastly each gained four Defense EVs in Default and none in Challenge. |
| One free slot | Both runs caught the same Graveler in slot six with one Master Ball. Its IVs after Continue were 7/6/18/1/4/8 in Default and six 31s in Challenge, with 111 and 123 max HP respectively. The other five Pokémon, the PC and the expanded Bag slots stayed intact. The perfect IVs survived two further save and reload cycles through Custom and back to Default. |
| Full party | The same wild Graveler had IVs of 12/30/19/13/6/19 in Default and six 31s in Challenge before capture. The game used one Master Ball. Box 18, slot 13 held the corresponding IVs and zero EVs after Continue. The original party kept its IVs and EVs. |

The first implementation rounded HP in the temporary stat scale during
a level change. The revised build recalculates in the original scale
first. Host tests exercise 37,333 single-level cases, 426,150 level
updates with damage and healing, and four parties of six across seven
supported battle types. These include synthetic partners, Eggs and fainted
party members. The live checks above cover single battles. Link battles,
recordings and special facilities are outside the temporary stat rule.
Permanent perfect IVs apply to the starter and future regular catches.
Trading, hatching and gifts do not receive that permanent change.

The host test also exercises all 15 choices of active slot in parties
of one through five Pokémon. It checks which slot spent PP, which
Pokémon fainted and which slots regain their original stats after
a catch. It then starts a Default battle with the resulting party.

The test fixtures for the paired battles needed a consistent PC box
change mask before boot. No saved output was repaired. A transient party
checksum failure during a live update required stable samples across
consecutive updates and an independent check of the saved records.

### Partner battle on Route 47

The French test used the direct patch on 1.3.6. Two copies of a project
save started with five party members, including a reserve Raichu at
1 HP. The test set that HP before launch so that both runs could cover
a forced replacement. The game used four parties, with five Pokémon
on the player's side, three with Mira and three per Team Rocket Grunt.

In Challenge, all 14 Pokémon in battle had 31 IVs and 0 EVs in all six
stats. The opposing teams already had those stats at setup. Mira's
three Pokémon still had their original IVs at setup and used perfect
IVs in the battle copies. In Default, all four battle parties matched
their respective setup records.

Both runs switched from Blastoise to Raichu, observed Raichu faint
and brought Blastoise back. The sequence of attacks differed between
runs. Both won and continued from an in-game save in a new process.
Blastoise gained 4,397 Exp. Points, reached level 55 and kept its
original IVs and 510 EVs. Gastly reached level 21 and went from 143
to 165 total EVs in Default. It kept 143 in Challenge. The five party
identities and their order, PC contents, expanded Bag and story
progress checks passed in both runs. The post-battle heal restored HP
and PP, so the single battle above provides the spent-PP check.

### Android battle check

The Italian Challenge build ran on a virtual ARM64 device with Android API 35
using a diagnostic build of melonDS Android 56
(`28171e5c7da3d98976b1f1365fe4361a9e6c32198ddc7f02e81e51b818ea9388`).
Two processes replayed the same 9,000 input samples at normal speed with
the Default and Challenge test saves. The HP region matched the desktop
reference for level 54 Blastoise in all 100 samples per run. It showed
163/163 in Default and 166/166 in Challenge. The individual IV and EV
checks came from the desktop battle and save tests above.

Both runs used Surf and returned control on the field. The compositor
acquired all 3,169 native frames in each battle window. The upper image
changed 1,040 and 1,043 times respectively. No extra animation frames
were generated in battle. The two windows contained a combined 487
stereo sample pairs overwritten before use and 199 requested pairs that
were unavailable. Neither physical playback nor hardware display timing
was tested. This remains a test build.

### Field motion on the Italian Challenge build

A separate experiment used a private melonDS Android build on an
emulated ARM64 device running API 35. The APK SHA-256 was
`eb06b6185b04919b4ea887716af5d2f472eda320520f17df694453dec6ebb57a`.
The ROM patch does not add the emulator's rendering option.

Two runs replayed the same inputs at normal speed. Both recorded 480
compositor acquisitions across four walks of 80 pixels each. The
comparison used horizontal motion in the upper screen texture and
the acquisition times for both endpoints. Within four steady stretches
of 56 updates, the native path moved the terrain 112 times in steps
of two pixels. The experimental renderer moved it 224 times in steps
of one pixel. Median time between moves within a stretch fell from
33.35 to 16.68 ms. The longest interval in those stretches with the
option enabled was 19.04 ms. Each run covered the same distance.

Startup audio requests still went unfilled. A third run without texture
readback lacked one input record and seven audio operations. The
validation gate stopped that series before the planned recovery test.
The measurements cover horizontal field motion on the virtual device.
They do not establish lower input latency, smoother battle animations
or 60 distinct frames per second throughout the game.

### Repeat field check and recovery

The repeat used the same Italian game, test save and 7,548 inputs.
Diagnostic APK
`ca2b1a6d60b5437d8ba7d9d994ece7b0af97e0d7085560157f0e209c3a9a6cf4`
kept a second record of the early inputs and audio operations. One
launch attempt produced no game measurements. A bounded check of the
activity and process on the next virtual device confirmed startup.
Across the four measured runs both records agreed on all 31,322 rows.

| Test | Terrain moves in 224 steady updates | Moves across the four walks |
| --- | ---: | ---: |
| Native with texture readback | 112 | 160 |
| Experimental with texture readback | 224 | 320 |
| Experimental without readback | 224 | 320 |
| Experimental with an additional safety stop | 194 | 278 |

Each walk covered 80 pixels. Each run had 480 verified compositor
acquisitions. For the last two runs, the comparison required matching
both ends of a movement against the readback runs. All six pairwise
checks agreed on the game inputs, native screens, observed game state,
CPU cycles and generated audio in the common measurement window.

The additional stop at update 7,269 kept the native renderer active.
After 120 healthy updates, the first verified intermediate image
appeared at 7,394, 83.54 ms after acquisition of 7,389. All 48
intermediate images checked after recovery matched the uninterrupted
runs. This test exercised the safety mechanism on one route.

Audio continuity remains unresolved. For example, in the second run
the full queue overwrote 187 stereo pairs in one operation. This range
included three pairs whose combined fingerprint differed from silence.
That establishes loss of signal before playback. The tests did not
measure audibility or identify any particular sound.

## Intermediate build with Walk speed and selectable rules

Two builds from the five authenticated [1.3.6 images](../../distribution/game-1.3.6.json)
produced identical bytes in every language. Each output has the same
size as its 1.3.6 input. The [intermediate manifest](../../distribution/intermediate-1.3.7.json)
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

This earlier ZIP, built before Challenge and the new Options menu,
had 366 entries, 1,204,597,556 bytes and SHA-256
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
Options and Guide were reopened after a cold restart. In this earlier build, the two
Guide views matched their 1.3.6 counterparts. Only the last version
digit changed in the two Options views. All four views changed again
for the final release.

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
