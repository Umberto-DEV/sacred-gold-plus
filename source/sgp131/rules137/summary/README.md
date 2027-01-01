# Summary Guide

Press START on the stats page of a party Pokémon's Summary. The lower
screen opens a short article in the same style as the field Guide.
The three pages cover IVs and Caps, EV gains, and the stat controls.
Use Left to go back and Right or A to advance. Advancing on the last page
closes the Guide. B closes it from any page.

| Lower screen control | Horizontal range | Vertical range |
| --- | --- | --- |
| Open from the idle stats page | 168–247 | 144–159 |
| Back | 16–87 | 156–179 |
| Next or Done | 96–159 | 156–179 |
| Close | 176–239 | 156–179 |

The ranges include both endpoints. A held key or stylus must be released
before the next action. The button mode is left alone. The stat reader
uses physical L, R and SELECT even with L=A selected.

## Build and ownership

The [release builder](../../release_137.py) applies this final stage
to the exact [first setup](../first/) image in each language.
The game already contains the native frame graphics and the palette
ramps for Options. The builder checks all 20 frames against their source
members and measures every line against font 0. No cartridge data is
stored here.

| ARM9 ITCM, end exclusive | Owner |
| --- | --- |
| 0x01FF8880–0x01FF91F4 | Modal controller and temporary graphics lease |
| 0x01FF91F4–0x01FF9244 | Existing Summary entry and exit hooks |
| 0x01FF9244–0x01FF93A8 | Retired Oak path and existing stat labels, preserved |
| 0x01FF93A8–0x01FF9958 | Drawing code |
| 0x01FF9958–0x01FF9B20 | Frame and color lookup |
| 0x01FF9B20–0x01FF9B70 | CRCs of the 20 frame resources |
| 0x01FF9B70–0x01FF9FC0 | Localized text, offsets and line widths |
| 0x01FF9FC0–0x01FFA000 | Existing controller state |

The controller borrows the lower screen's BG4 only after checking its
owner and layout. It keeps a copy of the active tile map, character
tiles and palettes. Tiles 1–289 hold the sheet. Tiles 290–307 and
palette 15 hold the current message frame. The body uses three
16-pixel lines of native text in the center of the frame. The title
bar and the primary touch button use the current menu color.
The upper screen keeps its normal sprite updates while the Guide owns
input. Closing restores the borrowed graphics before handing back
control. Opening the Guide never writes the save or changes a Pokémon.

See the [validation report](../../../docs/validation/candidate-1.3.7.md)
for hardware scope, editions and test results.
