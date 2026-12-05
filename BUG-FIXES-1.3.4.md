# Sacred Gold Plus 1.3.4 — Poké Mart selling

Selecting an item to sell in 1.3.3 could freeze the game before the clerk
asked for a quantity or offered a price. The player who reported the freeze
was using the German game on Pizza Boy Double Slice for Android. Their
screenshot shows six Potions and one Antidote in the Medicine pocket.
All five published language versions request the same missing graphic.
[Player report](https://github.com/Umberto-DEV/sacred-gold-plus/issues/9)

## What goes wrong

The Bag's selling screen runs in ARM9 overlay 15. When the player selects
an item, the handler at `0x021FCB64` calls `0x021FD574` in mode 4 to draw
the screen. At `0x021FD746`, version 1.3.3 asks for member 149 of graphics
archive `a/0/1/5`. The archive contains 95 members, numbered 0 through 94.
The loader therefore has no valid tilemap to supply, and the caller proceeds
to read the screen-data pointer. This happens before the game checks the
item's price or the number held.

The expanded Bag moved its array of item-name pointers from offset `0x350`
to `0x950`. The historical installer applied that change at nine places
containing the same immediate value. At eight sites the code shifts the
value left by four and accesses the array. At the ninth, the code passes it
directly to the graphics loader. Changing decimal 53 to 149 at that site
introduced the freeze. [Expanded Bag installer](source/sgp12/blocchi/capacita_borsa.py)

| Overlay 15 instruction addresses | What the eight array references do |
| --- | --- |
| `0x021F9F50`, `0x021F9FAC` | Fill the name strings for TMs/HMs and for items in other pockets. |
| `0x021FA00A`, `0x021FA02A` | Allocate and free the 252 name strings. |
| `0x021FF43E`, `0x021FF45E`, `0x021FF47A` | Read the name pointers while drawing a Bag page. |
| `0x021FF536` | Read the selected item's name pointer. |

## Binary verification

Readback of the English, Italian, French, Spanish and German 1.3.3 images
confirmed each full-file SHA-256 against the [published target manifest](source/distribution/game-1.3.3.json).
Each contains the same overlay 15 and the expected member 53. That member
is a 2,084-byte Nintendo DS screen resource (NSCR) containing a 256 × 256
pixel tilemap. Its SHA-256 is
`46b0bec963f4b8895baab7ca1e26c8ade55be70ca5ec2002e9ac5c2b158f4825`.

Restoring `movs r1, #53` changes one byte of the decompressed overlay. An
independent rebuild of that overlay also changes just one byte in its
22,884-byte compressed file, at offset 12,476. Both overlay hashes below
cover the complete 33,024 decompressed bytes, including the eight expanded
Bag references listed above.

| Overlay 15 | Graphics member requested | Decompressed SHA-256 |
| --- | ---: | --- |
| Published 1.3.3 | 149 | `a45bc3f922668c5c13d874a51408e15475aba962d86871000da1f5d582ff47ae` |
| 1.3.4 | 53 | `b9c2a85f7c9c46c7554d3077b8b9a5af7d9edb01cbc56de91411a059776aaaf6` |

An independent reconstruction matched each complete 1.3.4 output byte for
byte. Each language differs from its own 1.3.3 image at 28 bytes. One byte
restores selling. The remaining 27 update the version on the title screen
(21 bytes), the Continue/New Game prompt (one byte), the Plus Settings page
(one byte) and its resource checksum (four bytes). The five complete SHA-256
identities and file sizes are in the [1.3.4 game manifest](source/distribution/game-1.3.4.json).

## Field events and save flags

For each language, an audit compared the complete 1.3.4 map-header table and
three archives with the same language in 1.3.3. All counts, member indices
and bytes matched across versions.

| Resource per language | Extent checked |
| --- | --- |
| ARM9 map headers at `0x020F6BE0` | 540 records of 24 bytes. Every field-script, script-header, message and zone-event archive index was in range. |
| Field scripts and map initialization headers, `a/0/1/2` | All 965 archive members. The 452 field-script banks named by map headers contained 2,648 entry points. Every entry pointed into the body of its own member. |
| Zone events, `a/0/3/2` | All 491 members parsed to their exact end. They contained 1,041 background interactions, 2,871 objects, 1,317 warps and 217 coordinate triggers. Across the 540 maps, all 2,472 references to local script IDs 1–1,999 resolved to entries in their map's script bank. |
| Battle Frontier scripts, `a/1/8/2` | All 11 archive members. |

The installed 1,536-byte high-event-flag storage routine and its four hook
sites matched the predecessor. Across the three archives, a scan at every byte
alignment reproduced the expected 48 references to the 24 redirected variable
IDs. It found zero literal references to their reserved flag bits or to
variables `0x415E–0x416F`. [High-event-flag implementation and census](source/sgp13/event_flags.py)

The host regression run passed 65 event-flag, gift-script and map-resource
tests, 42 inherited script and archive tests, and three Training script tests,
with zero skips. They cover flag initialization and migration, script and
movement targets, NPC insertion and selected reward or encounter branches.
The byte comparisons and index checks apply to the five final images. The
behavior tests use synthetic data and pinned historical fixtures. Playing
every map, scripted branch and possible save state falls outside this coverage.

## Selling on melonDS Android

On a Mac-hosted Android 15 (API 35, arm64) virtual device running melonDS
2.0.1, the published German 1.3.3 froze after selecting **Verkaufen → Medizin
→ Trank**. The quantity prompt never opened. After pressing B and Right, the
screen stayed pixel-identical. The Buy quantity screen worked on the same ROM.

With the German 1.3.4 and a fresh copy of the same raw save, the quantity
prompt opened at 150 per Potion. Selling two reduced the stack from 999 to 997
and raised the balance from 207,569 to 207,869. After a normal in-game SAVE and
a fresh emulator process, Continue loaded the same stock. The native save
generation advanced from 114 to 115. The raw save after cold start matched the
in-game SAVE export byte for byte. The original, five party Pokémon, 113 boxed
Pokémon, three occupied extended Bag slots and Plus preferences were preserved.
The reporter used Pizza Boy Double Slice on a Galaxy S25 Ultra with six Potions.
The Android replay used melonDS and a separate advanced save.

## Raw-save validation in the host tool

The developer frontend used to accept an empty or truncated raw-save backup
when the cartridge declared a larger capacity. With 1.3.4 DE, both a zero-byte
file and a 524,287-byte copy entered a session reporting 524,288 bytes of SRAM.
melonDS imports the available prefix, so its reported capacity alone could give
a misleading result when validating a player's backup.

The frontend now checks the actual input length before importing it. With each
of the five 1.3.4 ROMs, the corrected executable rejected both incomplete files
before starting a session and accepted the complete 524,288-byte copy. The
storage tests also exercised 453 write cutoffs for the expanded Bag journal,
single-byte corruption at each of its 452 positions, and the Plus save routines.
These checks cover a raw file's completeness and the tested journal behavior.
Same-size copies still need a hash comparison with the original and a successful
Continue, SAVE and cold restart.

The review applied the input-validation and transactional-integrity criteria
in ASVS v5.0.0 sections 2.2.1 and 2.3.3 to the backup and sale paths.
[OWASP ASVS 5.0.0, Validation and Business Logic](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x11-V2-Validation-and-Business-Logic.md)

## Input combinations and save compatibility

Across the five final images, 21 cases per language exercised the installed
sell-list and quantity handlers, including A+B, cancel, first and last item,
wraparound and quantity limits. The same inputs on each matching 1.3.3 gave
the same navigation decisions. These handler tests model graphics and sound.
Another 32 slot lookups per language covered the first, last and out-of-range
positions across all eight pockets. The registered-item entry points and five
portable-shortcut cases were also checked.

On native host melonDS, both English and Italian independently loaded copies of
an older save without Plus data and an advanced 1.2.2 save. Each passed Continue,
native SAVE and a cold restart. The first generation advanced from 1 to 2,
and the advanced generation from 113 to 114. The latter retained five party
Pokémon, 113 boxed Pokémon, three expanded Bag slots and the existing Plus
settings. The cold SRAM export matched the corresponding native SAVE. Source
fixture hashes were checked again at the end of each run.

The French and Spanish candidates also completed Continue, native SAVE and
cold restart on copies of their respective regional 1.3.2 raw saves. All
protected record checks passed in both runs.

## Distribution

The single 1.3.4 ZIP contains 306 files including 18 PDFs, five clean-ROM
patches and 225 direct updates from 45 recognized inputs. Each update was
decoded with xdelta3 and Rom Patcher JS and compared to its full target
SHA-256. A separate read of the finished ZIP checked every inventoried file
and the language manifests. ZIP size: 1,359,114,611 bytes. SHA-256:
`3f1573c8aa7cfd1ea46426f07f36b42ee85e6256cd33d696b02cd031a5e7a6e6`.

## Reproduce the build and verification

Install the dependencies from the [build guide](source/README.md). From the
repository root, use a copy of a published 1.3.3 ROM and a fresh output path.
Replace `DE` with `EN`, `IT`, `FR` or `ES` for another language.

```sh
PYTHONPATH=source .venv/bin/python -m sgp131.release_134 build \
  --language DE --input "/path/to/1.3.3 DE.nds" --output "/path/to/1.3.4 DE.nds"
PYTHONPATH=source .venv/bin/python -m sgp131.release_134 verify \
  --language DE --input "/path/to/1.3.3 DE.nds" --output "/path/to/1.3.4 DE.nds"
```
