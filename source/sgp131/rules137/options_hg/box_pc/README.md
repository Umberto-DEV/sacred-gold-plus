# PC Box timing stage

Build the authenticated Options parent first. The release builder uses this combination.

```python
from sgp131.rules137.options_hg.box_pc import apply

target = apply(parent, language, parent_sha, cursor=True, scroll=True, early=True, tray=True)
```

The caller supplies the approved SHA-256 of the entire Options parent for its language. The cursor and scroll switches default to enabled. The builder also passes `early=True` to let the cursor move while the game prepares the next panel. This requires the cursor module. The separate tray switch shortens D-pad movement while holding a Pokémon in Move Pokémon. With all switches off, the patcher verifies the parent and native routes and returns the input object.

The stage uses the `box.input` subdivision of the historical `sgp.wifi` owner in the Plus ARM9 autoload. Its fixed file span starts at `0x129D5C` and maps to `[0x023DA49C, 0x023DA700)`. Build after the WFC and Options stages. The old WFC extractor and zero-tail verifier operate on the Options parent before the Box stage. The Box verifier preserves the WFC code and state through 0x023DA48B and the next 16 zero bytes. Four zero bytes separate the tray and cursor modules. The successor subdivision `box.early` starts at file offset `0x129FC0`, maps to `0x023DA700` and ends before `0x023DA7C8`. The two 16-byte guards at `0x023DA6F0` and `0x023DA7D0` stay zero. The checker verifies the entire 256-byte tail starting at `0x023DA700` before installation. It checks every padding byte and the remaining WFC space again after installation.

| Part | ARM9 placement | Bytes | Linked SHA-256 |
| --- | --- | ---: | --- |
| Tray | `0x023DA49C` | 96 | `577118c81bbf9a85dda6136e6cebb9763721728e242bf34e0ea8d52ff4924ce3` |
| Cursor | `0x023DA500` | 132 | `2011f29f262088a3151050238a8e4c772880328f244f91d39c1e4130516ef4f2` |
| Scroll | `0x023DA590` | 348 | `dfff37a4fb607f524fc280f4c76443af1f973a1931e0335e7f9815efe54955e0` |
| Early cursor | `0x023DA700` | 200 | `9f7a5cb84425be386f1cf038737fc1bde55633c02dafe39c37e6584811844619` |

| Site | Native bytes | Box bytes | New Thumb entry |
| --- | --- | --- | --- |
| Tray pointer `0x021F8734` | `85711f02` | `9da43d02` | `0x023DA49D` |
| Grid pointer `0x021F8744` | `8d701f02` | `01a73d02` | `0x023DA701` |
| Previous title Box `0x021EB660` | `04f014fe` | `eef1d8ff` | `0x023DA615` |
| Next title Box `0x021EB67E` | `04f049fe` | `eff103f8` | `0x023DA689` |

The early entry calls the normal cursor preparation at `0x023DA501`. It can publish the VBlank callback only for the two-step grid movement with a valid slide, the expected pending function and no active update. Interrupts stay masked only during the handover. The callback defers while sprites or the summary panel are busy. It advances at most two steps and leaves the pending function in place. The original wait still finalizes the slide and releases the temporary allocation. The panel and sound calls stay in their original order.

On grid 4, the native handler selects the next slot, updates the tray and sets up the slide. With a held icon and a button move, the wrapper doubles both per-step deltas and changes the four-step counter to two. The game still releases the slide, aligns the cursor and icon, and handles placement or cancellation. A continuous hold keeps the DS repeat timers.

On the title, each VBlank can advance up to four of the original 23 horizontal positions. The last update runs separately. The wrapper checks the mode, target, panel, selected slot, input source and pending scroll before accelerating. It does not change loading or the first visible frame.

The resolver checks both grids and the 179-entry state table before binding these routes. The touch routes, the overlay initializer and the Giratina code are covered by byte-for-byte comparison outside the selected hooks. Both overlay decoders must agree on input and output, and recompression must occupy the original 51,584-byte FAT slot. The header, FAT, overlay table, resident padding, guard and unrelated bytes are preserved.

When revising `ritmo.c` or `anticipo.c`, update the affected module length, digest and export offsets in `layout.py` from the linked output. The native anchors in `layout.py` and `linker.py` are specific to the pinned overlay. If changed, verify all four native routes again. A new complete parent or target identifier changes in the outer release composition.

Run the host-only tests from the repository root.

```sh
PYTHONPATH=source python -B -m unittest sgp131.rules137.options_hg.box_pc.test_box_pc
```
