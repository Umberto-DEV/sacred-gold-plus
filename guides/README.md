# Illustrated player guides

Current 1.3.7 English gameplay guides use the original manuals' embedded lettering
and illustrations. Original files remain separately available for future edits.
Installation and news PDFs stay inside each language folder of the player ZIP.

| Current guide | Contents |
| --- | --- |
| [Pokemon Changes](current/Pokemon-Changes-1.3.7-EN.pdf) | Compact type, ability, stat and level-up changes |
| [Pokemon Locations](current/Pokemon-Locations-1.3.7-EN.pdf) | Original illustrated area lists with current fishing corrections |
| [Evolution Changes](current/Evolutions-1.3.7-EN.pdf) | Current altered evolution methods and conditions |
| [Important Item Locations](current/Items-TMs-1.3.7-EN.pdf) | Current TMs, evolution items and other important items |
| [Special Event Guide](current/Special-Events-1.3.7-EN.pdf) | Current instructions and the original illustrated walkthrough |
| [Move Changes](current/Move-Changes-1.3.7-EN.pdf) | All 52 changed moves, including types, power, accuracy, PP and effects |
| [Trainer Teams](current/Trainers-1.3.7-EN.pdf) | Base and optional Plus levels, items and moves |
| [Game Guide](current/Game-Guide-1.3.7-EN.pdf) | Current controls, settings and training features |

Magical Leaf is Ice-type in the actual game. The move guide explains this and
other inherited and later changes. It reports the actual values, including
cases which differ from familiar later-generation moves.

## Previous editions

[The 1.3.4 source snapshot](https://github.com/Umberto-DEV/sacred-gold-plus/tree/4fa4a58ce7d96c0827ba7160f8e9608b2dda04eb/guides/current)
retains the reviewed manuals for 1.3.2 through 1.3.4.
The [1.3.5 snapshot](https://github.com/Umberto-DEV/sacred-gold-plus/tree/1782c3c5adaeae92c41fba20f1c371755d641f74/guides/current)
retains the next set. The [1.3.6 snapshot](https://github.com/Umberto-DEV/sacred-gold-plus/tree/8c6e52514bf80a0b61b8b62a35a089e5ff53c387/guides/current)
keeps the previous eight guides. The current directory
contains a single set, checked against the exact release contract.

## Original manuals

These Drayano manuals are preserved byte for byte from the historical 1.2.3
package; the same bytes appear in the 1.2.4 packages. They are historical design
and content references. Use the current guides above for Plus rules.

- [Pokemon Changes](originals/Pokemon%20Changes.pdf)
- [Pokemon Locations](originals/Pokemon%20Locations.pdf)
- [Evolution Changes](originals/Evolution%20Changes.pdf)
- [Important Item Locations](originals/Important%20Item%20Locations.pdf)
- [Special Event Guide](originals/Special%20Event%20Guide.pdf)

The original manuals credit Drayano and, for location pictures, Serebii.net.
Original cover art, fonts and illustrated pages remain attributed to their
creators. The font helper reconstructs usable mappings from existing embedded
subsets in memory; no replacement font or separate font download is distributed.

## Maintain the documents

To reproduce the eight English guides for 1.3.7, run
[`illustrated_guides.py`](../source/distribution/illustrated_guides.py) from the
repository root. Supply your English 1.3.7 game, your unmodified HeartGold
(USA, Rev. 0) ROM and the pokeheartgold character map. Choose a new output
directory. The [English Guide screenshot](../images/guide-EN.png) and the
[location notes](../source/distribution/documentation-1.3.2.json) are in the
repository.

```sh
PYTHONPATH=source .venv/bin/python source/distribution/illustrated_guides.py \
  --candidate /path/to/1.3.7-EN.nds --retail /path/to/HeartGold-USA.nds \
  --charmap /path/to/pokeheartgold/charmap.txt \
  --contract source/distribution/release-1.3.7.json \
  --guide-image images/guide-EN.png \
  --guide-sha256 4571dcd7f3bbadcb845ee5a6b92926c5444839204497c8e7a835e6b9234644ef \
  --location-notes source/distribution/documentation-1.3.2.json \
  --output /path/to/new-guide-candidate
```

The command verifies both ROMs, the screenshot and the five original manuals
before writing. Compare the eight filenames, byte counts and SHA-256 values it
prints with `shared_documents` in the
[1.3.7 package contract](../source/distribution/release-1.3.7.json).
For editions through 1.3.4, use the matching contract and omit both
`--guide-image` and `--guide-sha256` to retain the historical screenshot.

For a new release, review the generated files, update the
[PDF catalogue](catalogue.json) and follow the
[packaging procedure](../source/distribution/README.md#prepare-a-successor).
