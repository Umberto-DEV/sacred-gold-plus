**Pokémon Sacred Gold Plus** is an independent fan continuation of Sacred Gold Plus, built on Drayano's Sacred Gold for Nintendo DS. Explore Johto and Kanto with the original Plus project's Fairy typing, additional Fairy moves and wider outdoor camera, alongside new settings and quality-of-life improvements.

Available in **English, Italian, French, Spanish and German**.

## Download

[**Download Sacred Gold Plus {{VERSION}} — all five languages**](https://github.com/Umberto-DEV/sacred-gold-plus/releases/download/{{RELEASE_TAG}}/Sacred-Gold-Plus-{{VERSION}}.zip)

Extract the ZIP on Windows or Mac. Open `Sacred Gold Plus {{VERSION}}` and
read `START-HERE.txt`. The folder you choose sets the language of the game.
Each folder includes an illustrated installation guide and a localized
**Whats-New** PDF.

**First installation**

Use your own unmodified **Pokémon HeartGold USA (Rev. 0)** backup for all five
languages. Check its SHA-256 against Reference A in the guide. Open the
`Patch` folder for the language you want and select the file in the last column.

| Language folder | Installation guide | First installation patch |
| --- | --- | --- |
| EN-English | `Installation-{{VERSION}}-EN.pdf` | `Sacred-Gold-Plus-{{VERSION}}-EN.xdelta` |
| IT-Italiano | `Installation-{{VERSION}}-IT.pdf` | `Sacred-Gold-Plus-{{VERSION}}-IT.xdelta` |
| FR-Francais | `Installation-{{VERSION}}-FR.pdf` | `Sacred-Gold-Plus-{{VERSION}}-FR.xdelta` |
| ES-Espanol | `Installation-{{VERSION}}-ES.pdf` | `Sacred-Gold-Plus-{{VERSION}}-ES.xdelta` |
| DE-Deutsch | `Installation-{{VERSION}}-DE.pdf` | `Sacred-Gold-Plus-{{VERSION}}-DE.xdelta` |

**Already playing Plus?**

1. Save in-game and close the emulator. Find the active `.sav` and back up both the save and the installed ROM.
2. Use your existing Plus ROM directly. You can update any of the **{{PLUS_SOURCES}} supported Plus ROMs** without a clean HeartGold backup or an intermediate installation.
3. In `Optional-Updaters`, open the folder for your current language and read `README-Updater.txt`. For Italian, open `Optional-Updaters/IT-Italiano/README-Updater.txt`.
4. Match the full SHA-256 of your installed ROM to one row. Use only the patch named in that row. If there is no match, stop and check the file.

**Apply one patch**

In [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/), select your
starting `.nds` as **ROM file** and the chosen `.xdelta` as **Patch file**.
Leave **Fix ROM checksum** off. Save the result to a separate file and
compare its full SHA-256 with Reference B in the installation guide.

**Keep your progress** when updating. Test the new game file on a copy of
your save. Choose **Continue**, check your progress, Pokémon, Bag and Plus
settings, then **SAVE** in-game. Close the emulator, reopen it and choose
**Continue** again. Once that works, replace only the installed ROM.
Keep its filename, path and emulator association. Leave your personal save
in place.

The ZIP covers **{{ROUTES}} direct routes from {{SOURCES}} recognized sources**,
including HeartGold USA, original Plus 1.03, both 1.3.2 editions and
all five published {{PREVIOUS_VERSION}} editions. `Originals` contains eight English
gameplay guides. Each language includes credits, licenses and optional
cheats with their own `README.txt`. The ZIP contains no ROM, save, BIOS or emulator.

[Source and build instructions](https://github.com/Umberto-DEV/sacred-gold-plus/tree/{{RELEASE_TAG}}/source)
cover the four files in `Developer-Inputs`. Players only need the multilingual
ZIP linked above.

## Game features

- **Five language editions:** English, Italian, French, Spanish and German dialogue, names, menus, Guide and player documents. Regional editions combine official retail presentation with translated Sacred Gold/Plus additions, while sharing the same gameplay rules and save layout.
- **EV/IV tools inside the game:** inspect EVs with L and IVs with R in the Pokémon summary, and return to the normal stats with SELECT. No cheat is needed. The field Guide covers evolutions, items and TMs, events and training.
- **Adjustable difficulty:** optional trainer level increases and a separate setting for wild Pokémon level scaling, capped at level 100.
- **Grouped settings:** open Options and use L/R to jump between Game, Plus and Shiny. Press Y for help and X to apply. Manage difficulty, wild levels, Pokémon motion, NPC smoothing, Wi-Fi connection slot selection and shiny profiles. Apply confirms Plus edits; cancelling retains the previous settings.
- **Classic HeartGold camera in 52 interiors and caves:** paths and objects are easier to see in the affected maps, while the wider Plus camera remains outdoors.
{{FIELD_FEATURES}}- **Optional Pokémon motion in battle:** both sides can move while waiting for an action and during menu selection. It uses the existing sprites and yields to the game's move, entrance and fainting animations.
- **The Bag, Options and Guide respond sooner.** Field menus reuse data when you reopen them. Movement is smoother in northern Goldenrod City and at the Route 34 crossing.
- **Sorted pockets stay in order** when you pick up TMs and Berries. Items in the extra Bag slots carry over from earlier Plus saves.
- **Location signs slide into view** as you enter a new area. On the west beach in Cherrygrove City, two trails of foam follow the waves as they break and recede.
- **Expanded Bag and consecutive Rare Candy use:** 252 slots in the main pocket, expanded capacity in the other pockets, and a party menu that stays open after using a Rare Candy. Evolution and move-learning prompts follow the normal game flow.
- **Text and gameplay corrections:** over 200 English/Italian text fixes, Pokédex search repairs, corrected move names and dialogue, and fixes for item pickups, Bag handling and battle sprite copies.

- **IV consultants and EV training:** Silver and Gold Caps at the Violet and Blackthorn PokéMarts, quick EV services and free level/EV courses at the Route 34 Day Care. Set one IV to 31 or an exact value from 0 to 31, or use a Gold Cap for all six. Classic EV rules allow 252 per stat and 510 overall; Unlimited allows 252 in all six stats. Choose real time or active playtime for courses; milestone rewards support existing adventures.
- **Classic and Pro shiny modes:** Classic uses 1/512 for eligible generation. Pro improves the selected species' odds at chains of 10, 20 and 40, from 1/4096 to 1/512. Species Search charges with 40 valid steps and respects the area's eligible encounter pool, terrain, rods, time and progression.
- **Selected species and trainer improvements:** targeted stat and learnset changes across the roster, purposeful Plus trainer moves, 85-accuracy Will-O-Wisp and the Keen Eye evasion rule. These are specific changes rather than a complete later-generation ruleset.
- **Portable Pokémon storage:** press R in the ordinary field party menu to open the native PC interface in permitted contexts.

## Development and testing

I’m a junior developer at a software company, with a solid working knowledge of programming. For about a year, I’ve used Claude Code and Codex daily, supported by custom private skills.
They assist with coding, exploratory and structural audits, debugging, testing and security work across this project and my melonDS forks.
The ideas for my additions came from me; I guided implementation, defined most tests and measurements before, during and after changes, and retained the final say.

I use melonDS to test the game. See the [full changelog](https://github.com/Umberto-DEV/sacred-gold-plus/blob/{{RELEASE_TAG}}/CHANGELOG.md) and [performance and save compatibility results](https://github.com/Umberto-DEV/sacred-gold-plus/blob/{{RELEASE_TAG}}/source/docs/validation/candidate-{{VERSION}}.md) for this release. Community reports are welcome, especially from original hardware.

## Screenshots

| English | Italiano |
| --- | --- |
| ![Options]({{IMAGE_BASE_URL}}/options-EN.png) | ![Opzioni]({{IMAGE_BASE_URL}}/options-IT.png) |
| ![Guide categories]({{IMAGE_BASE_URL}}/guide-EN.png) | ![Guida ai tappi]({{IMAGE_BASE_URL}}/guide-body-IT.png) |

## Community and credits

I'd like the community to help carry this project forward. Contributions to code, translations, artwork, testing and documentation are welcome, as are ideas and feedback from players.

[Source code and contributions](https://github.com/Umberto-DEV/sacred-gold-plus) · [Report a bug or propose a change](https://github.com/Umberto-DEV/sacred-gold-plus/issues)

Thanks to **NefariousnessNo3436, Drayano, mikelan / Mikelan98**, and the original contributors. Fairy typing, the additional Fairy moves and the wider camera come from the original Plus project.

[Original Sacred Gold Plus announcement](https://www.reddit.com/r/PokemonROMhacks/comments/1m69jrj/sacred_gold_plus_fairy_type_full_implementation/)

## Latest update

Some bugs fixed.
