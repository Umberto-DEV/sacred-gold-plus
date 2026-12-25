# Find the project files

| Task | Start here |
| --- | --- |
| Build the game and run the tests | [Build guide](source/README.md) and [update procedure](source/docs/update-workflow.md) |
| Change gameplay or the two DS screens | [Feature owners](source/features/README.md) and [composition](source/sgp131/README.md) |
| Change Options, EV and IV text | [Successor copy](source/sgp131/player_text.py) and [localization](source/docs/localization.md) |
| Prepare a player ZIP, localized PDFs and cheats | [Distribution](source/distribution/README.md) and [package builder](source/distribution/prepare_release.py) |
| Update the GitHub release page | [Template](source/distribution/RELEASE-NOTES-TEMPLATE.md) and [gallery](images/captures.json) |
| Review manuals or earlier versions | [Guide index](guides/README.md), [changelog](CHANGELOG.md) and [validation](source/docs/README.md) |

Keep the current screenshots in `images/`. Give each view a stable name and
record its language, game hash and capture hash in the gallery. Keep historical
images only when a builder or a validation record depends on them.

`guides/current/` contains one complete set of reviewed manuals. The originals
are immutable inputs. Use Git history for old editions. Keep test captures,
ROMs, saves, generated patches and assembled ZIPs outside the public tree.
Preserve the exact inputs required by the supported update paths.

The [editable package workspace](package/README.md) is for historical 1.3.2
recomposition. For new releases, regenerate the package from verified sources.
