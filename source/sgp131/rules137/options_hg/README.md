# Options, Guide and PC Boxes for 1.3.7

The builder takes an authenticated 1.3.6 image in DE, EN, ES, FR or IT and
the project character map. It reconstructs the existing 1.3.7 image and
Challenge build with their established checks, then replaces the Options
and Guide scenes in overlay 54. It checks the complete intermediate
image against `OPTION_TARGETS` before applying the [Box stage](box_pc/).
The builder calls `box_pc.apply` with `early=True, tray=True` for `CURSOR_TARGETS`.

The [Guide text pass](guide_labels.py) checks the exact input image first.
The field menu has room for five letters and a terminator. German uses
HILFE there and RATGEBER inside the Guide. Spanish uses GUÍA in both
places. English uses Pokémon throughout the Guide. The pass reads the
game's glyph widths, preserves the message offsets and checks the updated
archive against its descriptor. French and Italian keep the cursor-stage
images. The five results must match `LOCALIZED_TARGETS`.

The [field loader](npc_always.py) recompiles the original and updated
Thumb routines. It checks the original code, function addresses, call
site and reserved space before installing the updated routine. The map
task and queue are unchanged. The loader now uses one model per frame
for valid saves and saves without Plus data. It preserves the legacy NPC
preference byte and keeps the original fallback for rejected data.
The Options controller reuses row 9 for Menu color. Connection, Walk
speed and the following rows keep their IDs. This intermediate game
must match `TARGETS`.
The builder verifies the overlays, cartridge
metadata, native call sites and graphics slices. The
[release builder](../../release_137.py) calls this recipe for each language,
installs [first-time Plus setup](../first/) and then checks all five final
images against the [game manifest](../../../distribution/game-1.3.7.json).
To reproduce just the Options stage, run the command below with the
exact 1.3.6 input in the selected language.

```sh
PYTHONPATH=source python3 -B -m sgp131.rules137.options_hg IT "$BASE136_IT" "$CHARMAP" \
  --output "$TEST_DIRECTORY/Options-IT.nds"
```

Omit `--output` to verify in memory. An existing output is rejected. To
write a verified xdelta instead, choose `--patch-from-136` for the
matching language or `--patch-from-usa` for HeartGold USA Rev. 0 and
supply `--rompatcher` at the pinned revision from the 1.3.7 distribution
contract. Use `--battle-cxx17` to perform the same comparison of the
C11 and C++17 battle modules as the Challenge builder.

The cartridge reconstruction establishes static equivalence. Player
interaction, save continuity and native display timing require separate
play tests on the exact candidate.

## Native layout and input

Compare each change with the original scene at 256 × 192 on both screens.
The three Options sheets share six 24-pixel row positions. Keep the labels
on the left, the choices and arrows on the right, and the red cursor
independent of the text. The right tab uses SGP and the version from
`release_137.VERSION` on all three sheets. Use
the selected message frame for help and confirmation. Reserve the small
arrow for help that continues onto another page.

Up and Down traverse one ordered list. Crossing Frame or Walk speed
changes sheets. L and R jump to the first row of the adjacent sheet.
The third sheet starts with EVs and IVs. TMs and HMs and Shiny follow
the four optional Custom rows. Pro adds two more rows below Shiny.
The renderer and cursor share a six-row window into this list. The
three- and five-row layouts clear the unused rows of the background.

A single held Up or Down uses a local delay of six input samples and
then repeats every two samples on the Options list and the Guide category
and topic lists. New presses restart the delay. Article pages, horizontal
changes, dialogs and actions keep their own input handling. The slide
uses offsets of 8, 3 and 1 before the final reset.

Measure each language with the game's glyph widths. Check the longest
values, hidden rows as they appear, both scroll directions and the last
page of help. Test rapid presses again one frame earlier. Compare the
first visible response, the time the screen settles and the first accepted
follow-up separately. In the PC, repeat the same move with the destination
empty and occupied. The panel and the cursor can update at different times.
See the [candidate measurements](../../../docs/validation/candidate-1.3.7.md).

### Guide

The [Guide](guida.py) uses the same four verified graphics slices as
Options. BG3 holds three tile maps. The index puts four 24-pixel rows
between equal 48-pixel margins. A topic list shows five rows. Both use
the original BG0 focus ring, centered on the label and arrow. The
article keeps the category in the tab and the topic on a colored band.
Seven lines of text fit on the paper below it, each up to 208 pixels
wide. Long articles use the existing page and return history.

On a one-row scroll, the Guide painter can copy the four shared topics
from the displayed bank to the back bank. Each topic spans three tile
rows of 240 words, including the space above and below its label. Check
the list, epoch, bank version, row geometry, text owner, style and dirty
rows before each copy. A mismatch falls back to the usual glyph path.
Only a pure Up or Down hold on a topic list can use twelve paint calls
instead of six. The VBlank boundary still ends the batch early.

Guide articles use the saved message frame. The native border has two
tiles on the left and three on the right. Move the article canvas four
pixels left to center the 31 tiles. Compensate for that offset in the
title and counter so they stay aligned with the list. Reset the offset
when a list returns. Keep the frame tiles and palette on the back canvas
until VBlank and never copy an unframed list over an article.

The builder opens the final Guide archive and checks each category title
in the 136-pixel tab, every topic and article line in 208 pixels, and all
page and list counters in 56 pixels. It uses the character widths from
the target image. This check also rejects an index with fewer or more
than four categories or any category too short to fill a topic list.

The front and pending text canvases each own their cursor position.
VBlank selects the matching map, text bank and ring position together.
Exercise the transition from a stationary list to a scrolling list, an
article and back. A cursor movement during a pending paint must still
reach the screen if the text is unchanged. Check the first and last
row, a seven-line page and an entry with a link in each language.
Keep the bottom screen's native Poké Ball clear of command legends.

## Menu color and compatibility

[The save adapter](color_owner.py) stores a little-endian 16-bit value in
the original alignment gap at PlayerData +2. The two bytes of native
Options start at +0 and the player profile starts at +4. The saved menu
color is independent of the native 20-frame index. Zero selects Blue.
0xC961 through 0xC964 select Sky blue, Green, Orange and Red respectively.
Other values show Blue with editing disabled. They remain untouched.

Only the in-memory menu draft uses the former NPC slot. The final check
confirms the original color before a write, and the settings transaction
skips the legacy NPC byte. Apply changes the current game. Use SAVE to
persist the choice. Keep the original save identifiers and block lengths.

[The palette](palette.py) changes the same three background shades in
Options and the Guide at the front-buffer switch. On each list, check the
two-pixel seam between the label and the arrow as well as the fills.
The message border,
text and cursor keep their own palette entries. Verify the draft, a
discarded change, the Guide after Apply and a cold restart. Include the
original field dialog in the message frame check.

## Drawing and input timing

The message frame is drawn in the inactive tile bank. The preview and
selection change together on VBlank. Text comes from the game font cache.
A short VBlank task records a release of the current single key between
two ordinary input polls. The scene checks ownership, serial, mode and
menu generation before accepting another press. Closing the scene detaches
the task before releasing the overlay. The Guide yields at a VBlank during
interactive drawing. Options can finish a short row in the same update.
Neither scene changes the main loop's frame counter.

Run the host checks with the project toolchain.

```sh
PYTHONPATH=source python3 -B -m unittest discover -s source/sgp131/rules137/options_hg -t source
```
