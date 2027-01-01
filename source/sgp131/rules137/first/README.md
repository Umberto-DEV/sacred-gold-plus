# First-time Plus setup

The [release builder](../../release_137.py) installs this sheet after
[Options](../options_hg/). It appears before Professor Oak's introduction
or after Continue loads a save without Plus data. A recognized Plus
record skips the sheet. A rejected record also skips it and keeps its
existing protections.

Use **Up** and **Down** to scroll, **Left** and **Right** to change a
setting, **A** to apply the entire list or **B** to discard it. Five rows
fit on the top screen. The right edge shows where they sit in the list of
eight settings, or twelve when using Custom.

The small **Y** icon sits beside the hint on the top screen. Press **Y**
to read more on the lower screen using the selected message frame.
Press **A**, **B** or **Y** to close the help without applying or dropping
your changes. Press **A** from any row to continue. In a new game, a
short welcome appears above the Poké Ball. Wait or press **A** or **B**
to go straight to the introduction. Your chosen settings already apply.
Continuing an older save skips the welcome and the introduction.

Use SAVE in the field to keep the settings. Continuing without an in-game save
starts from the previous data. If you discard the draft and then use SAVE,
the game records the unchanged settings. The next Continue skips setup.
Open Options to change settings later.

- Difficulty and wild levels both start at Plus. They remain independent.
- EVs and IVs use the same [profiles](../challenge/rules_profile.h) as
  Options. Custom shows four more rows. Switching away from Custom keeps
  those choices. Once a starter has been chosen, its IV setting stays
  locked. The catches setting remains available.
- [Challenge](../challenge/) and turning off EV gains require the existing
  EV training check. A refusal leaves the whole draft open. No part of it
  has been applied. Change the setting or discard the draft.
- TMs and HMs have a separate switch. Message frame, menu color,
  animations and the DS connection use the same saved fields as Options.
  Changing the displayed frame or color previews it before confirmation.

## Build and test

Follow the [1.3.7 procedure](../../../docs/update-workflow.md#build-and-stage-137).
The installer authenticates the complete input, both overlay 36 entry
points and the previous Options entry. In overlay 36, two pointers
route New Game from save initialization to setup, then from the
post-introduction initializer to the original field application.
The setup exit hands the same save object to the existing introduction
and naming code. The compressed overlay stays the same length. Continue
keeps its existing destination. The ARM9 edit uses six ranges. Restoring Oak’s three native
callbacks avoids the extra opening tutorial. START still opens the
guide in the Summary, and the field Guide remains available.

| Address | Size | Purpose |
| --- | ---: | --- |
| `0x02106068` | 12 bytes | Original init, main and exit for overlay 53 |
| `0x023CA800` | 1,536 bytes | Thumb code for the button icons, lower screen and messages |
| `0x023D3800` | 1,536 bytes | Localized help and welcome text |
| `0x023D7500` | 1,536 bytes | Localized text in the retired navigation area, with the last 64 bytes reserved for palettes |
| `0x023D9000` | 3,776 bytes | Thumb code and zero padding |
| `0x023D9F40` | 32 bytes | Continue and New Game overlay templates |

The draft starts at `0x023D9FAC`, after the window. It ends before the
guard at `0x023D9FF0`. The selection uses RAM until the existing game
save path persists the values. The controller never writes to the
cartridge save directly.

The renderer builds help on hidden SUB BG5 and the welcome on hidden
MAIN BG2. The two main windows occupy different VRAM ranges. Once it has
copied the tiles and released the temporary window, a one-shot task
shows the finished layer at VBlank. Its generation number uses the last
two bytes of the draft. Closing the dialogue or leaving the sheet
invalidates a pending task. If the queue is full, help stays closed and
the game can still continue without the welcome message.

Run the linked ARM and text tests from the repository root.

```sh
PYTHONPATH=source:source/distribution python -B -m unittest discover \
  -s source/sgp131/rules137/first -t source
```

These tests stub the game services and use synthetic state. Verify both
entry paths, screen layout, the lower display, SAVE and a cold Continue
on separate copies of the test saves before distribution.
