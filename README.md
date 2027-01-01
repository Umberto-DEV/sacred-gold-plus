# Sacred Gold Plus

**Explore Johto and Kanto with new ways to train, hunt and manage your Pokémon.**

**Version 1.3.7** · **English, Italian, French, Spanish and German** · [GPL-3.0-or-later](LICENSE) for this project's own tools and sources

@Umberto-DEV’s independent continuation of **Drayano's Sacred Gold** and **NefariousnessNo3436's Sacred Gold Plus** for Nintendo DS. Fairy typing, additional Fairy moves and the wider outdoor camera come from the original Plus project. This continuation adds native game tools, Italian/French/Spanish/German localization, adjustable settings and targeted repairs.

This is a **patch** for your own HeartGold cartridge backup. No ROM, save, BIOS or emulator is included.

[Version 1.3.7](CHANGELOG.md#137) adds **Challenge**. In regular story
battles everyone fights with 31 IVs and 0 EVs in every stat. Existing
Pokémon keep their own stats outside battle. A starter or regular catch
obtained in Challenge keeps its perfect IVs. You can also customize EVs
and IVs separately from reusable TMs and HM helpers.

Open **Options** and use Left and Right to change a setting. Press Y
for help and A from the list to apply your changes. You can also choose
your Plus settings before Professor Oak's introduction. The field Guide
and the three help pages in **Summary** use your menu color and message
frame. Press START on the stats page to read about IVs, EVs and the stat
controls. You can move between topics and switch Boxes faster.

The first Team Rocket battle on Route 47 is back. If you saved just below
Mira with both Grunts in the way before that battle, step right and then
left after updating.

To move faster on foot, open **Options → Walk speed**. Choose **Hold R**
or **Fast** and apply your choice. The extra speed kicks in after the
first few steps in a straight line. The setting returns to **Normal**
when you restart the game.

## Download

Use the [latest published release](https://github.com/Umberto-DEV/sacred-gold-plus/releases/latest)
to check for a newer version.

[**Download Sacred Gold Plus 1.3.7 — all five languages**](https://github.com/Umberto-DEV/sacred-gold-plus/releases/download/1.3.7/Sacred-Gold-Plus-1.3.7.zip)

Extract the single ZIP and read `START-HERE.txt`. Choose your language folder:

| Language | Folder |
| --- | --- |
| English (USA) | `EN-English` |
| Italiano | `IT-Italiano` |
| Français | `FR-Francais` |
| Español (España) | `ES-Espanol` |
| Deutsch | `DE-Deutsch` |

**First installation** requires the same unmodified **HeartGold USA (Rev. 0)**
backup for all five languages. The folder you choose sets the game language.
Open `Installation-1.3.7-<language>.pdf` for the illustrated Windows and macOS
instructions. Each folder includes `Patch/Sacred-Gold-Plus-1.3.7-<language>.xdelta`,
the localized `Whats-New` PDF, optional cheats, credits and licenses.

Apply the patch to a separate file with [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/),
leave **Fix ROM checksum** off, and verify the full source/target SHA-256 from
the installation PDF. `Originals` contains eight current English gameplay guides,
including the complete move-change reference. [Read the illustrated guides on GitHub](guides/README.md).

**Updating an existing Plus ROM?** Use your installed Plus game directly.
The same ZIP includes `Optional-Updaters`.
Its localized `README-Updater.txt` tables identify all 56 recognized sources,
including original Plus 1.03, both published sets of 1.3.2 targets and all five 1.3.6 editions. Choose your current
language and one patch matching the complete input hash. All 280 routes produce
the same five 1.3.7 targets. Unknown or altered ROMs are not admitted.

Before updating, SAVE in-game, close the emulator, locate and back up the actual
raw `.sav` and installed ROM. Validate the successor on a separate save copy
through Continue, in-game SAVE and cold restart. Replace only the installed ROM,
retaining its language, filename/path and emulator association. Keep the current
personal save in its original location. The clean-ROM patch also reconstructs
the same successor without using an older installed ROM as input.

[Release page](https://github.com/Umberto-DEV/sacred-gold-plus/releases/tag/1.3.7).
Players can skip `Developer-Inputs` and `Developer-Recovery`. These folders
let developers [restore build inputs](source/distribution/README.md#rebuild-from-the-137-download)
from the same ZIP and a USA backup. The automatic source archives are for
developers. No ROM, save, BIOS or emulator is included.

The new languages combine official retail dialogue, names and graphics with
separately authored translations of Sacred Gold/Plus changes, menus and guides.
They share the same gameplay code and save layout. Locale sources are clearly
separated under [`source/localization/locales/`](source/localization/locales/);
[the build documentation](source/docs/localization.md) explains ownership,
input identities and validation. README and technical source docs stay English.

## What's new

The current game includes:

- **First setup.** Choose your rules before Professor Oak’s introduction or when you continue a save without Plus settings. Change values with Left and Right. Press Y for details on the lower screen. Close the help with A, B or Y. In the list, press A to apply every change or B to leave it unchanged. Save in-game to keep your choices. If your save already has Plus settings, you go straight to the game. Change them any time in Options.
- **Changing the rules later.** Open the third page of Options. A applies the changes. If you press B with unsaved edits, you can review them before you leave.
- **Challenge.** Under EVs and IVs, choose Challenge for 31 IVs and 0 EVs in regular story battles. EV gains stop. See the [rules and exceptions](source/sgp131/rules137/challenge/) before choosing your starter.
- **EVs and IVs.** In Custom, you can give your starter perfect IVs before you receive it, give future regular catches perfect IVs, or do both. You can stop EV gains without losing the EVs you already earned. For opposing story Trainers, you can select perfect IVs, zero EVs or both.
- **TMs and HMs.** Original uses up one TM when you teach a move. Custom lets you reuse TMs and call helpers for field moves. You still need the HM, the Badge and the right location. Select HM02 in the Bag and choose Fly. If you switch back to Original and lack a move for the return trip, reenable Custom in Options.
- **Optional wild Pokémon natures.** Choose one of 25 codes from the matching language folder. Read `Cheats/README.txt` before importing.
- **A field Guide with 467 entries:** evolutions, items and TMs, special events and training. Browse categories and linked detail pages with the buttons; L/R moves through lists in groups of five.
- **Reorganized Plus settings:** grouped game, Plus and shiny settings, contextual help and species search. Trainer difficulty and wild level scaling remain separate choices, capped at level 100.
- **IV consultants and Caps:** the Violet and Blackthorn PokéMarts offer Silver Caps for one IV and Gold Caps for all six. Choose 31 or an exact single-IV value from 0 to 31. Purchases and milestone rewards also support existing adventures.
- **EV services and Day Care courses:** quick training, free reductions/resets, Classic limits of 252 per stat and 510 overall, or Unlimited with 252 in all six stats. Route 34 courses provide levels and optional EV training using real time or active playtime; the Day Care phone contact reports progress.
- **Classic and Pro shiny modes:** Classic uses 1/512 for eligible generation. Pro improves the selected species' odds at chains of 10, 20 and 40, from 1/4096 to 1/512. Species Search charges with 40 valid steps and respects the area's encounter pool, terrain, time and progression.
- **Selected species and trainer improvements:** 67 species affected, including 50 stat changes and 32 level/move additions across 29 learnsets. Plus difficulty adds nine targeted move substitutions across seven trainers. The caught-species Ball also appears in trainer battles.
- **Portable Pokémon storage:** press **R** in the ordinary field party menu to open the native PC interface where the game permits it.
- **Targeted battle updates:** Will-O-Wisp has 85 accuracy; effective Keen Eye ignores the target's evasion changes. These changes retain the game's ability-suppression rules.

The species review covers all 493 species and changes selected entries. Existing Pokémon keep their identity, IVs, EVs, moves and abilities; the game recalculates affected stats through its normal loading paths. [Full changes, species and trainer details](source/docs/whats-new-1.3.1.md).

Coming from **the original Plus 1.03**? The continuation also brings English/Italian dialogue and interface work, the classic HeartGold camera in **52 interiors and caves**, an **EV/IV reader in the Pokémon summary** (L for EVs, R for IVs, SELECT to restore stats), adjustable trainer/wild levels, optional Pokémon motion in battle, spread-out NPC loading, battle-menu caches, Wi-Fi slot selection and over 200 text corrections. The expanded Bag offers **252 slots in the main pocket**, and consecutive Rare Candy use keeps the party menu open while preserving normal evolution and move-learning prompts.

## Fixes inherited from HeartGold and SoulSilver

- **Heavy Ball:** the neutral 102.4–204.7 kg weight band no longer receives the retail penalty. This was already fixed in **Plus 1.1**. Fast Ball and Quick Ball use their separate rules.
- **Moves:** Fire Fang respects Wonder Guard; leaving Rage preserves Transform and other battle state; transformed stats and moves are handled correctly in the repaired reload paths. The Hail/Snow Warning fix was already present in **Plus 1.03**.
- **Pokémon and abilities:** repairs cover trainer alternate-form stats/abilities, Giratina's party stats after leaving the PC, and AI handling of Dry Skin, Motor Drive, immunities and legal switches.
- **Field and rewards:** targeted repairs cover the poisoned follower's interrupted jump, Waterfall facing, six invisible-grass tiles on Routes 43/44, the League guard after viewing GS Cup species, and pending Kurt/Pryce rewards when the relevant Bag pocket is full.
- **Audio and counters:** targeted fixes address GB Sounds returning from evolution move-learning, the 999-hour playtime boundary and the Pokéathlon species counter.

[Retail bug catalogue and evidence](source/docs/known-bugs-hgss.md) · [Fixes and their tested scope](BUG-FIXES-1.3.1.md). The catalogue also records unresolved and inapplicable reports; its total is not a count of fixed bugs.

## Fixes in Sacred Gold and Plus

Further repairs address Sacred Gold/Plus behaviour and this continuation's own regressions:

- **Battle and AI:** Fairy matchups and Conversion 2, Ghost damage against Dragon/Dark, Iron Ball/Gravity interactions, move scoring and a type-check loop that could freeze battles when returning to the move menu.
- **Pokémon and progression:** evolution parameters for Mantyke, Feebas, Burmy and Combee; selected fishing records; Mew's event movement; Steven's pending reward and the Ho-Oh/Lugia scene selectors.
- **Items, saves and interface:** the Goldenrod Underground pickup quantity, full-Bag gift handling, Plus-settings recovery, extra Bag data protection, story flags that overlapped Friend Roster/Chatot data, and Guide/Options navigation, transitions and native button-repeat timing.
- **1.3.2 startup and localized menus:** the New Game reset after Mom's first conversation, native field-dialogue layout, and translated footer/confirmation controls that exceeded their actual button-layout bounds.

The [Route 47 report](source/docs/validation/candidate-1.3.7.md#route-47) covers the Team Rocket encounter, including a save made on the bridge before the battle.
Earlier fixes such as Garchomp's Rough Skin, Claydol's Fly and Scizor's Night Slash remain included.
See the [changelog](CHANGELOG.md) for each version, the [1.3.2 bug list](BUG-FIXES-1.3.2.md)
and [validation report](source/docs/validation/localization-1.3.2.md), or the
[1.3.1 bug list](BUG-FIXES-1.3.1.md), [hack research](source/docs/legacy-bugs-1.3.1.md)
and [earlier validation](source/docs/ui-1.3.1-validation.md).

## Development and testing

I’m a junior developer at a software company, with a solid working knowledge of programming. For about a year, I’ve used Claude Code and Codex daily, supported by custom private skills.
They assist with coding, exploratory and structural audits, debugging, testing and security work across this project and my melonDS forks.
The ideas for my additions came from me; I guided implementation, defined most tests and measurements before, during and after changes, and retained the final say.

The [1.3.7 checks](source/docs/validation/candidate-1.3.7.md) ran on a Mac with melonDS.
I tested the Italian build on my Android handheld before the final first-time setup change. I tested the new setup in melonDS on the Mac.
See the [Android fork releases](https://github.com/Umberto-DEV/melonDS-android/releases).
I have not tested this project on MSI Claw, Steam Deck, other devices or original Nintendo DS hardware. Community reports are welcome, especially from original hardware.

Version 1.3.2 adds French, German and Spanish alongside English and Italian, with localized patches, installation instructions and guides.

## Screenshots

[In-game captures](images/captures.json) from 1.3.7.

| English | Italiano |
| --- | --- |
| ![Options](images/options-EN.png) | ![Opzioni](images/options-IT.png) |
| ![Guide categories](images/guide-EN.png) | ![Guida ai tappi](images/guide-body-IT.png) |

## Install or update

1. **Extract the multilingual ZIP**, open your language folder and read its installation PDF. Match your own supported `.nds` against the complete source SHA-256.
2. **Choose one patch.** For a first installation, choose the language you want and apply its patch to your unmodified HeartGold USA (Rev. 0) backup. For an existing Plus installation, use the table in `Optional-Updaters` to match its full source hash and keep its current language.
3. Open [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/), select the checked `.nds` as **ROM file** and the matching `.xdelta` as **Patch file**. Leave **Fix ROM checksum** off, apply to a new file and verify the target SHA-256 in the installation PDF before installing it.

**Updating an existing adventure:** save in-game, close the emulator completely and find its actual current save folder. Back up both the installed ROM and current raw `.sav`. Keep the same language, ROM filename/path and emulator association. First test the verified successor with a separate copy of your save: **Continue → check progress, Pokémon, Bag and Plus settings → in-game SAVE → close fully → cold start → Continue**. Then replace only the installed ROM; retain your current personal save and its original location. A temporary test save must never replace it.

If Continue is missing, fix the save association before proceeding. A new game or settings reset is not part of updating. Resume from the normal in-game save, not an old emulator savestate. Keep the backup: older ROMs may not expose extra Bag slots, and saving there can prevent automatic recovery of those items.

**Cheats:** use only your language folder's current-revision material and read its compatibility notice. Historical databases are not carried forward automatically. The native game tools work without cheats. Network services depend on the emulator and service provider.

## Source code and contributions

Public technical documentation is maintained in English for the current release; player guides are translated in each of the five language folders. The complete implemented sources, build tools, tests and technical documentation are under [`source/`](source/README.md), including the [1.3 builder](source/sgp13/README.md) and [shared composition tools](source/sgp131/) and [locale sources](source/localization/). Building requires your own retail game and the documented external inputs. ROMs, saves, BIOS, extracted game data and private working notes are excluded from the source tree.

The [repository map](source/docs/architecture/README.md) shows where each game
subsystem, build stage, validation report and distribution tool belongs.

Contributions to code, translations, artwork, testing and documentation are welcome, together with player ideas and feedback. [Report a bug or propose a change](https://github.com/Umberto-DEV/sacred-gold-plus/issues); include the version, language and steps, without uploading your ROM or save. Independent contributors can follow the [contribution guide](CONTRIBUTING.md) from fork to pull request; maintainer changes are reviewed and validated directly on `main`. CI checks public files and runs tests that require no game file. A green run does not validate a playable ROM or an existing save.

## Credits and license

Thanks to **Drayano**, **mikelan / Mikelan98**, **NefariousnessNo3436**, **@JD48096761** and the original contributors. The original Plus author's [announcement and permission](https://www.reddit.com/r/PokemonROMhacks/comments/1m69jrj/sacred_gold_plus_fairy_type_full_implementation/) remain the reference for the project's foundation. The original gameplay manuals and trainer reference retain their authors' credits. This is an independent fan continuation, not an official handover.

Development uses [pret/pokeheartgold](https://github.com/pret/pokeheartgold), [ndspy](https://github.com/RoadrunnerWMC/ndspy), [Unicorn](https://www.unicorn-engine.org/), [Capstone](https://www.capstone-engine.org/) and the [melonDS core](https://melonds.kuribo64.net/); dependencies and external inputs are documented in the source guide.

This project's own tools and sources use [GPL-3.0-or-later](LICENSE). Pokémon, the original game and third-party contributions remain under their owners' rights. No game code, text, graphics, ROM, BIOS or save is distributed in this source tree.
