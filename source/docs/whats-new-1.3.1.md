# What is new in Sacred Gold Plus 1.3.1

[Version 1.3.7](../../CHANGELOG.md#137) restores the
first battle with Mira on Route 47. Approach her from the east and step
onto the tile below her to face the two Team Rocket Grunts.

Before Professor Oak’s introduction, the first setup offers the rules
directly. The same list appears when you continue a save without Plus
settings. Scroll down for more options. Use Left and Right to change
a value. Press Y to see the details on the lower screen. Press A, B
or Y to close the help. From the list, A applies all your choices
and B leaves the settings unchanged. Save in-game to keep your choices.
You can also change the rules in Options during play.
In the [new Options build](../sgp131/rules137/options_hg/), scroll through
three pages with Up and Down, or jump between them with L and R.
Down from Frame takes you to Difficulty. Down from Walk speed takes you
to EVs and IVs. Shiny mode is just below TMs and HMs on that same page.
Custom and Pro reveal extra rows as you scroll. Left and Right change the
selected value. Y opens its help text. Press A to read the next page or to
close the text. In the list, A applies your changes and returns to the
game. B leaves immediately if nothing changed. If you have pending changes,
choose Yes to apply them, No to discard them, or B to keep editing.
The Touch Screen shows a preview as you change the message frame. Open
help with Y to see the same frame around a message. Save your game to
keep permanent settings.

On the stats page of a Pokémon’s Summary, press START for the short
Guide. It explains IVs, EV gains and how to switch the numbers on the
stats page. Its three pages use the menu color and message frame you
chose in Options.

On the second page, **Menu color** changes the background of Options and
the Guide. Try Blue, Sky blue, Green, Orange or Red with Left and Right.
Press A to apply the color, then open the Guide to see it there. Choose
your message frame on the first page. It also surrounds Guide articles.

Character loading is automatic. When you leave Goldenrod City for
Route 34, for example, Plus loads one new character model per frame.
This can reduce a hitch at the border, though some characters may appear
a few frames later. Walking speed and animation timing stay the same.
Earlier versions called this setting **Characters → Smooth**. You can
keep playing an existing save even if you had turned it off.

The upper right of Options shows the version you're playing. The Guide
uses the same layout. Choose a category, then a topic. Each article
shows the topic, the current page and how many pages there are. Backing
out takes you to the same place in the list. Hold Up or Down to scroll
faster through Options, Guide categories and topic lists. Release the
direction to stop. Tapping still moves one row at a time. At the end
of a topic list, you can reverse direction right away. The list and
its counter now keep up better with quick taps.

In the PC, try moving between slots in Move Pokémon, then move up to the Box name
and switch Boxes. The cursor now moves while the game loads the next
Pokémon’s details. You can give the next direction sooner when carrying
a Pokémon across slots or the row of Box thumbnails. Switch between
Boxes faster with Left or Right on the Box name. The repeat rate for a
held direction in the PC stays the same.

Under EVs and IVs, Custom lets you choose perfect IVs for your starter
before you receive it, for future regular catches, or for both. You can
also stop EV gains and set perfect IVs or zero EVs for opposing story
Trainers. Under TMs and HMs, Custom lets you reuse TMs and call helpers
for field moves. You still need the HM, the Badge and a valid location.
Select HM02 in the Bag and choose Fly. If you switch back to Original
and your party lacks a move for the return trip, choose Custom again.

[Version 1.3.7](validation/candidate-1.3.7.md#italian-in-place-update-with-an-existing-save)
includes [Challenge](../sgp131/rules137/challenge/) as a third choice
under **EVs and IVs**. Press Right twice from Default.
In regular story battles, all sides use 31 IVs and 0 EVs in every stat.
This includes your existing party, wild Pokémon before capture and
partners such as Mira in the [Route 47 battle](validation/candidate-1.3.7.md#partner-battle-on-route-47).
Outside battle your existing Pokémon keep their original IVs and EVs.
If you choose your starter or make a regular catch while Challenge is
active, that Pokémon keeps its perfect IVs. Challenge also stops new
EV gains. Select Custom to return to your previous choices.
HP can round when the game converts damage and healing between the two
stat scales. Hidden Power can change during battle. Breeding uses each
parent's stored IVs. See the [exceptions for
special encounters](../sgp131/rules137/challenge/).

In the new **Options**, find **Walk speed** on the second page. Select
**Hold R** to speed up while holding R, or **Fast** for the same speed
without R. Press A to apply.
Your speed doubles after the first few steps
in a straight line on foot. Release the direction and press it again after
a door or menu. **Normal** is restored each time you start the game.

The optional cheat lists add one code for each of the
25 wild Pokémon natures. Leave those codes off for normal encounters.
See the [upgrade and save tests](validation/candidate-1.3.7.md#italian-upgrade-from-136)
for the Italian patch and the [console test procedure](native-hardware-validation.md#bedroom-pc-comparison)
for the open DSi report.

[Version 1.3.6](../../CHANGELOG.md#136) starts loading
the next stretch of road sooner when riding north into Goldenrod City.
An earlier test of this loader on the Android core showed scenery
filling in at the edge of the screen and two brief pauses absent in 1.3.5.
Fuchsia City spends less time selecting poses for Shellder and Cloyster.
The camera changes in two basements and on two floors of the Olivine
Lighthouse. The following Pokémon can move around the trainer when
starting Surf from a clear shore. Fly and field move cut-ins account for
the active camera. Field artwork, Safari Zone objects, messages and the
save format remain as in 1.3.5. See the [validation notes](validation/candidate-1.3.6.md)
for test conditions and limits.

[Version 1.3.5](../../CHANGELOG.md#135) uses a single HeartGold USA (Rev. 0)
backup for new installations in all five languages. The [update package](../distribution/README.md#135-single-download)
also accepts 45 older Plus images directly. Your save format stays the same.

This release
updates the Options and Guide windows, the migration prompt and training text.
It restores the Guide cursor after a button press and keeps the Options list
in place when you close a dialog.
It also reduces first-step stalls, spreads terrain loading over several
updates and refines the location signs, outdoor outlines and midday light.
The [December 25 comparison](update-workflow.md#trial-results) tested six
changes on the earlier candidate. The [normal build](update-workflow.md#normal-135-composition)
includes the reader pair, Bag checks, revised pocket ordering and missed
bite fix. It also corrects the display of an older Wi-Fi value and adds
foam to the waves on Cherrygrove City's west beach.
Options reserves 128 KiB of DS memory, down from 192 KiB. The Guide
reserves 224 KiB, down from 256 KiB. Each returns its memory to the
game on exit.
See the [new measurements](validation/candidate-1.3.5.md) for the combined
build. The measurements below describe the historical build.

The shared features below continue in 1.3.2 and 1.3.3. See the [current change log](../../CHANGELOG.md)
and [five-language validation](validation/localization-1.3.2.md) for localization
and the New Game correction. The 1.3.1 hashes below retain their historical scope.
The 1.3.3 targets also correct bounded German and
French Training menu overflows; [regional validation](localization.md#french-training-menu-correction-and-regional-coverage)
records exact identities, two menu profiles and host save-test limits.
The [1.3.2 lifecycle investigation](validation/ui-lifecycle-1.3.2.md) adds
Options/Guide loading and ownership evidence on unchanged EN/IT images; it
changes no feature, save format or performance acceptance on hardware.
The later [host development report](validation/development-host-1.3.2.md)
adds a reproducible bench and focused contracts, plus an opt-in build-time
palette demonstration; it does not change the released game's default art.
The subsequent [natural battle cadence](validation/animation-cadence-1.3.2.md)
evidence concerns the host's emulated images and tasks, not physical display
pacing or a game animation repair.
The [Bag work-observer follow-up](validation/development-host-1.3.2.md#battle-bag-work-observer--10-november-2026)
adds developer dispatch observations and scoped private experiments; it changes
no accepted game feature, save format or hardware performance status.
Its continuation also distinguishes sampled native input, displayed focus,
Android accounting and virtual frontend presentation, with explicit rejected
attempts and physical-target limitations.
The later [transfer/wait qualification](validation/development-host-1.3.2.md#direct-transfer-and-waiting-pilot--10-november-2026)
is developer evidence for a fixed host pilot. It recovers no game memory and
adds no released feature or hardware performance acceptance.
The [native asset I/O follow-up](validation/development-host-1.3.2.md#native-asset-io-pilot--10-november-2026)
records file completions and overlay lifecycle for the EN r4 control.
The [Guide opening correction](validation/guide-opening-1.3.2.md) has separate
candidate-bound evidence. The historical [1.3.2 package revision](validation/package-1.3.2-r3.md) separates the
five clean-ROM patches from optional historical updaters and places translated
installation/news PDFs beside each language's patch. It changes no game bytes.

Version 1.3.1 combines the implemented1.3 feature line with the current Guide/settings redesign, portable Box and targeted bug repairs. Current released ROMs are EN `185dc5c53a75652c021ced65157e1c3388cd661ebe90775e5b49314aee753b08` and IT `b68ddd5691538c3895b75f3f20db5a163b2bd8376629f59d2a9d55dc05935bce`. The [composition guide](../sgp131/README.md) gives exact inputs/toolchains; [UI validation](ui-1.3.1-validation.md) and [Android evidence](android-validation.md) retain candidate-specific results. Earlier tests are not silently relabeled as current-ROM acceptance.

## Guide and settings

The field Guide uses HGSS fonts, frames, palettes and controls. It is separate from the Summary EV/IV reader. The historical V4 catalogue contained429 entries:229 evolutions,156 items/TMs,38 event groups and six Training topics. The current 1.3.1 resources contain 467 selectable entries: six Training, 229 Evolution, 76 Special and 156 Item records. The 76 Special records comprise 38 canonical topics and 38 species aliases. Readback of both current ROMs (English `185dc5c53a75652c021ced65157e1c3388cd661ebe90775e5b49314aee753b08`, Italian `b68ddd5691538c3895b75f3f20db5a163b2bd8376629f59d2a9d55dc05935bce`) confirms this census in member 829 of `a/0/2/7`. Lists, paginated detail, links and return positions have independent controller tests. Font resources are owned and released on exit.

In 1.3.1, the Guide shows controls below the article. Options uses a continuous Game/Plus/Shiny list above and the static Poké Ball below. See the [1.3.1 settings contract](settings-1.3.1-spec.md) for that version. Version 1.3.7 uses the three Options pages and full-page Guide articles described above.

The6November input correction reads newKeys at System+48 and native repeat at+4C instead of heldKeys+44. It preserves remapping/timers and changes ten bytes per language including two derived CRC32 values. Static reverse projection restores the measured predecessor exactly; no new gameplay run is implied. Compiler cleanup also preserves the original ValueError when killpg raises EPERM only if poll confirms the child has already exited; live-child failure remains explicit, with bounded wait/output and toolchain pins retained.

## IV advisers and Caps

Advisers in Violet and Blackthorn Poké Marts offer real stored IV changes, which can affect breeding and Hidden Power. Silver Cap sets one IV to 31 or an exact 0–31 value; Gold Cap sets all six to 31. Selection shows current/requested values. Cancellation, no-op and refused payment consume nothing. Silver costs10,000 after one badge; Gold costs50,000 after the League.

| Milestone | Reward |
| --- | --- |
| Each Johto Gym | Two Silver Caps |
| Each Kanto Gym | Three Silver Caps |
| Eighth and sixteenth badges | One additional Gold Cap each |
| First League victory | Four Silver plus two Gold |
| Later League victories | Four Silver plus one Gold |
| First Red victory | Three Gold |

Older saves receive eligible historical rewards once. Past repeated League wins are not retroactively paid. A full reward stack leaves the remainder pending rather than losing or duplicating it. [Native services](../features/training-native/README.md) and [persistence](../features/training/README.md) describe the transaction.

## EV rules and Day Care courses

Training supports quick EV increases/reductions/reset, Classic limits and optional Unlimited policy. Costs, identity, preview, no-op and commit checks are distinct. A fresh destination check precedes mutating operations4–8; refused operation4 invalidates preview so retry requires a fresh one. EV/money must not change before a later SAVE refusal. Native battle EVs, vitamins and reducing berries use the selected policy.

Optional Day Care courses use real time or play time, show status by phone and apply results at withdrawal. Durable identity/serials distinguish two subjects; withdrawing one compacts the remaining job safely. Eggs still use steps. Courses neither turn offline time into breeding progress nor silently replace known moves. Existing active development-course journals have explicit migration checks; courses were not present in 1.2.5.

## Shiny Classic, Pro and targeted hunts

Modes are independent of Normal/Plus difficulty and EV policy.

| Mode | Completed target successes | Eligible-generation odds |
| --- | ---: | ---: |
| Classic | No chain required |1/512 |
| Pro |0–9 |1/4096 |
| Pro |10–19 |1/2048 |
| Pro |20–39 |1/1024 |
| Pro |40+ |1/512 |

Pro improvements apply to the target from the next generation. Capturing/defeating it increments once. Another ordinary species, fleeing, losing or drawing resets the chain; excluded encounters suspend it. No threshold guarantees a shiny.

Hunt/Search selects an already-seen species in the current native encounter pool: grass/caves, Surf or an owned rod at a valid position. It respects time/forms/progression and needs40 valid steps. Prepare in settings, Apply, then start when the field is free. It can work under Repel and does not replace a roamer. Effective mode/target changes reset chain/charge; cancelled changes preserve them. Successful Search consumes charge. SAVE preserves mode/target/chain/RNG; full restart resets charge tozero. No save is written per encounter.

Ordinary eligible encounters and new non-forced ordinary statics use the integration; statics use base odds without chain bonus. Eggs/gifts/starters/trades/Mystery Gift/roamers/trainer Pokémon/Safari/contests/doubles/forced events retain native paths. Existing Pokémon are never regenerated to make them shiny. See [complete rules and exclusions](shiny-species-1.3.1.md#controls-and-hunt-rules).

## Species changes

All493 species have individual decisions;67 receive at least one change. Fifty have base-stat changes;51 personal records change because Meganium gains only its second ability. Twenty-nine learnsets receive32 level/move additions, not32 distinct moves. Kricketune gains Technician, Meganium Natural Cure, as second native slots for newly generated Pokémon. Existing abilities/PID/EV/IV/moves are preserved; no automatic ability conversion or new ability-changing service is provided. Learnset additions are acquired through level-up/Move Reminder.

These are base stats, not free EVs/IVs. They affect player/wild/trainer Pokémon in both difficulties. Selective Continue recalculation preserves damage/fainting; PC withdrawal uses native conversion. Redux role ideas are adapted to HGSS/current Plus data, without importing the GenV engine or equalizing base-stat totals. Examples: Rattata HP30→35/Attack56→60/Defense35→40/Sp.Def35→40; Raticate HP65→75/Attack91→96/Defense60→65/Sp.Def70→75; Tentacruel Defense65→75/Sp.Atk80→85 and Sludge Bomb32; Ditto HP48→75/defenses48→65, no Imposter; Kricketune Attack96→106/Speed74→80 and improved bulk. Meganium's stats stay unchanged in this pass.

Complete stat tables and role evidence are in [species changes](shiny-species-1.3.1.md); individual decisions are in [balance-audit.json](../sgp13/data/balance-audit.json). Sample damage/accuracy tests do not establish whole-adventure balance.

## Trainer strategy and portable Box

Plus adds nine targeted move substitutions in seven trainers, retaining existing level scaling. Normal does not apply these substitutions; general species/learnset changes still apply.

| Trainer | Pokémon | Before → after |
| --- | --- | --- |
| Bugsy | Scyther | False Swipe → Bug Bite |
| Morty | Gengar | Shadow Punch → Shadow Ball |
| Chuck | Primeape | Rage → Brick Break |
| Jasmine | Magneton | Spark → Discharge |
| Jasmine | Steelix | Slam → Earthquake |
| Jasmine | Steelix | Rock Polish → Gyro Ball |
| Pryce | Dewgong | Sheer Cold → Rest |
| Will | Xatu | Power Swap → Psychic |
| Lance | Gyarados | Hyper Beam → Waterfall |

The caught Ball marker now also appears for trainer species recorded as caught; this does not solve every historical intermittent wild marker. [Trainer strategy](trainer-strategy-1.3.1.md) preserves the rationale.

Portable Box opens native Move Pokémon from the ordinary field Party with R or its touch command and returns to the same party slot/field. Native deposit/withdraw healing remains accepted behavior. [Its contract](portable-box-1.3.1.md) lists denied contexts, allocation handling and coverage. Summary control legend and configurable Falkner/Bugsy team variants are installed but **inactive** in the published configuration; they are not advertised as playable features.

## Battle, event and save repairs

Will-O-Wisp accuracy is 85; Keen Eye ignores target evasion changes through the same effective-ability contract as Unaware. Post-KO AI keeps the full type score while retaining the native narrow second-stage scratch value. Fairy AI/damage/Conversion2, switch immunity/trapping/absorbing abilities and scripted move evaluation have confined repairs. The battle-loop BL-suffix freeze is causally isolated and corrected; **the older Latios freeze is not proven fixed**.

The [bug audit](bug-audit-1.3.1.md) records each root cause, exact change, reproduction, controls and remaining gate: Safari window/defeat; Lyra/Ethan, Full Heal pickup, fishing, Steven/gifts; Chatot/Pal Pad ownership; Plus save mirrors/expanded Bag refusal/allocation; Waterfall/follower/GS Cup/grass; Giratina/animation/UI/audio; lottery/TM07/Kurt/evolutions/trainer forms; Rage/Transform/Pursuit/U-turn/Pressure/Wonder Guard/Tower; legendary scenes/traded eggs. It separates old inherited fixes from new repairs and from build-pipeline defects. Failed writes are not relabeled successful saves. No lossless migration is invented for already-consumed ambiguous rewards.

Save/Pokémon identifiers and layouts remain stable. New service data is separately versioned/checked, and foreign/future data is not overwritten as empty. Update an existing installation with its language/path/save/settings retained. Compatibility is forward; returning to an older ROM is not a guaranteed reverse migration. Level cap beyond100 is not implemented: reserved150 support would still require EXP,7-bit boundaries, learnsets, stats, UI, breeding/trade/scaling and lossless migration.

## Evidence boundaries

Historical Android functional campaign:49 accepted checkpoints across successive identities,45 native SAVE/cold plus four refusals with entire file unchanged. It is not49 distinct features or 493 battles. Historical final 1.3 run:37 Class A suites,809 executed/52 skips;86 installed-code checks,76 RAM migrations and Class B results are separate, overlapping evidence. Acquired Technician/PC→Party/SAVE/cold is Android proof; numeric Technician/Natural Cure remain ARM proof. Two boss scenes are UI-only without saved victory. Physical IT old-save coverage is separate from AVD Software1x; neither proves universal compatibility or native-equivalent latency.

Current build/source/toolchain/readback/public checks and candidate-bound package evidence are in [source guide](../README.md), [package validation](package-1.3.1-validation.md) and [current UI validation](ui-1.3.1-validation.md). Source-only exporter fixes include public map codecs/read-only model bridge and authenticated V4 bootstrap; they do not change save format or add gameplay. Build-tool findings are recorded separately from ROM bugs.

## Complete affected-species register

Derived from [personal changes](../sgp13/data/species-changes.json), [learnsets](../sgp13/data/learnset-changes.json) and 493 individual decisions. A dash means no new change in that column;426 unchanged species are omitted.

| No. | Pokémon | Base stats changed | New second ability slot | Level-up additions |
|---:|---|---|---|---|
| 19 | Rattata | Yes | — | — |
| 20 | Raticate | Yes | — | — |
| 22 | Fearow | Yes | — | Focus Energy L40 |
| 24 | Arbok | Yes | — | — |
| 28 | Sandslash | Yes | — | — |
| 55 | Golduck | Yes | — | — |
| 57 | Primeape | Yes | — | — |
| 73 | Tentacruel | Yes | — | Sludge Bomb L32 |
| 85 | Dodrio | Yes | — | — |
| 87 | Dewgong | Yes | — | — |
| 97 | Hypno | Yes | — | — |
| 99 | Kingler | Yes | — | — |
| 132 | Ditto | Yes | — | — |
| 144 | Articuno | — | — | Air Slash L50 |
| 154 | Meganium | — | Natural Cure | — |
| 164 | Noctowl | Yes | — | — |
| 165 | Ledyba | Yes | — | — |
| 166 | Ledian | Yes | — | Drain Punch L26 |
| 168 | Ariados | Yes | — | Poison Fang L23 |
| 178 | Xatu | Yes | — | — |
| 182 | Bellossom | — | — | Synthesis L43 |
| 191 | Sunkern | Yes | — | — |
| 199 | Slowking | — | — | Slack Off L43 |
| 206 | Dunsparce | Yes | — | Headbutt L25 |
| 210 | Granbull | Yes | — | — |
| 219 | Magcargo | Yes | — | — |
| 222 | Corsola | Yes | — | — |
| 224 | Octillery | Yes | — | — |
| 225 | Delibird | Yes | — | Ice Shard L22; Roost L32 |
| 226 | Mantine | — | — | Roost L44 |
| 234 | Stantler | Yes | — | — |
| 237 | Hitmontop | — | — | Mach Punch L35 |
| 261 | Poochyena | Yes | — | — |
| 262 | Mightyena | Yes | — | — |
| 267 | Beautifly | Yes | — | — |
| 269 | Dustox | Yes | — | Sludge L23 |
| 283 | Surskit | — | — | BubbleBeam L16 |
| 284 | Masquerain | — | — | BubbleBeam L22 |
| 294 | Loudred | — | — | Hyper Voice L36 |
| 295 | Exploud | Yes | — | Hyper Voice L40 |
| 301 | Delcatty | Yes | — | Hyper Voice L28 |
| 306 | Aggron | Yes | — | — |
| 309 | Electrike | — | — | ThunderShock L9 |
| 310 | Manectric | — | — | Discharge L36 |
| 317 | Swalot | Yes | — | — |
| 321 | Wailord | Yes | — | — |
| 323 | Camerupt | Yes | — | — |
| 326 | Grumpig | Yes | — | — |
| 329 | Vibrava | Yes | — | — |
| 336 | Seviper | Yes | — | Sludge Bomb L34 |
| 337 | Lunatone | Yes | — | — |
| 338 | Solrock | Yes | — | — |
| 340 | Whiscash | Yes | — | — |
| 345 | Lileep | — | — | Mega Drain L18 |
| 346 | Cradily | — | — | Recover L46 |
| 354 | Banette | Yes | — | — |
| 358 | Chimecho | — | — | Psybeam L22 |
| 369 | Relicanth | — | — | Head Smash L50 |
| 389 | Torterra | Yes | — | — |
| 402 | Kricketune | Yes | Technician | Bug Bite L10; Bug Bite L14; Brick Break L26 |
| 411 | Bastiodon | Yes | — | Iron Head L30 |
| 416 | Vespiquen | Yes | — | — |
| 432 | Purugly | Yes | — | — |
| 435 | Skuntank | — | — | Poison Jab L38 |
| 457 | Lumineon | Yes | — | U-turn L31 |
| 470 | Leafeon | — | — | Leaf Blade L33 |
| 477 | Dusknoir | Yes | — | — |

Developer attribution (11 November 2026): the [Battle Party case](validation/party-source-rom-1.3.2.md) connects current source, rebuilt/installed bytes and a bounded normal EN execution witness. Verification-tool changes only; no new game release or performance claim.

The [camera attribution case](validation/camera-source-rom-1.3.2.md) reconstructs the inherited assembly and current table pointers, with stronger bounds/ABI checks. Developer evidence only; no new visual or gameplay behavior.

The [Summary hint attribution](validation/summary-hint-source-rom-1.3.2.md) records exact installed bytes and bounded resource/input checks. It adds developer verification without changing the badge or viewer.

The [Summary controls source/ROM case](validation/summary-controls-source-rom-1.3.2.md) verifies the initially inactive configuration and its ownership conditions. The legend remains inactive in the published game.

The [Rare Candy attribution case](validation/candy-source-rom-1.3.2.md) adds source/byte/caller verification and stricter bench checks. Repeat-use gameplay and save behavior are unchanged.

The [expanded-Bag attribution case](validation/bag-quantity-source-rom-1.3.2.md) verifies the current composition and real Medicine dependency of Rare Candy. It adds developer verification; inventory, consumption, save layout and gameplay remain unchanged.

The [gift-script attribution case](validation/gift-source-rom-1.3.2.md) documents exact helper bytes and the limited current coverage of the inherited key table. It adds verification and records a possible future policy review; no gift, item or save behavior was changed.

The [Fairy-flags source/ROM case](validation/fairy-flags-source-rom-1.3.2.md) links the exact final overlay to both contributing source owners and stronger immunity/ABI checks. It changes verification tooling only.

The [Fairy scalar case](validation/fairy-scalar-source-rom-1.3.2.md) adds exact mixed-ISA execution and build reuse, with exhaustive monotypes and an explicit duplicate-defender falsifier. It records policy differences without changing the game.

The [post-KO caller case](validation/postko-source-rom-1.3.2.md) adds exact caller composition and per-move intermediate checks. Its immunity counterexample distinguishes equal final choices; no game behavior changes.

The [Conversion2 source/ROM case](validation/conversion2-source-rom-1.3.2.md) verifies the current compiled row reader and native RNG state, including a same-output falsifier. It adds tools/tests only.

The [Grounding source/ROM case](validation/grounding-source-rom-1.3.2.md) verifies pointer provenance, finite native damage states and ABI-aware write rules. This changes verification tooling only.

The [Wonder Guard attribution](validation/wonder-guard-source-rom-1.3.2.md) verifies the current effect gate and two status contracts using actual move data. It adds verification tools and a literal-pool admission regression only.

The [Rage attribution](validation/rage-source-rom-1.3.2.md) reconstructs the existing status repair and executes its current controller and native leaf calls. It adds verification tools and tests without changing gameplay.

The [Transform transport attribution](validation/transform-transport-source-rom-1.3.2.md) adds current native packet/consumer checks and recording-only PartyMon requests. It extends the existing Rage evidence without claiming save persistence or changing gameplay.

The [Transform reload attribution](validation/transform-reload-source-rom-1.3.2.md) adds exact source/ELF/readback and guarded-field checks for the existing repair. Optional object retention preserves the default builder behavior; no game or save changes.

The [U-turn attribution](validation/uturn-source-rom-1.3.2.md) identifies current fallback-argument and native-field marker defects and tightens their verification. Reports deliberately retain failed compatibility gates. The game ASM, ROMs and saves remain unchanged; a game repair is pending a separate maintainer decision.

The [native HP continuation](validation/hp-flinch-source-rom-1.3.2.md) reproduces the signed-word collision after the real damage writer and HP script. Earlier controller states and natural battle activation remain unqualified; this adds verification evidence, with no game repair.

The [native U-turn producer](validation/uturn-producer-source-rom-1.3.2.md) qualifies actual script command execution and intermediate packing in a bounded fixture. The existing game compatibility failures remain open; no game repair is included.

The [AfterDamage continuation](validation/afterdamage-source-rom-1.3.2.md) now reaches the erroneous flinch-script request through native states0..6 and their neutral scripts. Applying that effect and natural turn behavior remain separate; no game repair is included.

The [native flinch effect](validation/flinch-effect-source-rom-1.3.2.md) executes script14,ability gates and the target status setter in initialized EN/IT paths. This proves bit application,with lost action/natural battle still separate and no game repair.
