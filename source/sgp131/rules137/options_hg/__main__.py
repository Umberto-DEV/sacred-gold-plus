"""Verify an Options build or write a new game or updater file."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from sgp12.rom import sha
from sgp131.rules137.challenge.__main__ import original, previous, write_new

from . import TARGETS, build


def verified_patch(language, old, source, candidate, checkout):
    """Validate the patch with both supported decoders against the pinned target."""
    from distribution import pack

    target = dict(bytes=len(candidate), sha256=TARGETS[language])
    pack.verify_file(old, source)
    pack.verify_bytes(candidate, target)
    revision = pack.config(pack.HERE / "release-1.3.7.json")["rompatcher_commit"]
    with TemporaryDirectory() as name, pack.pinned_git_snapshot(checkout, revision) as decoder:
        work = Path(name)
        game = work / "candidate.nds"
        game.write_bytes(candidate)
        paths = {source["id"]: old, "target-" + language: game}
        delta = pack._verified_route(source, target, paths, language, work, decoder, "node", "xdelta3")
        pack.verify_file(old, source)
        return delta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("language", choices=sorted(TARGETS))
    parser.add_argument("base", type=Path, help="unmodified 1.3.6 in the selected language")
    parser.add_argument("charmap", type=Path)
    parser.add_argument("--battle-cxx17", action="store_true")
    parser.add_argument("--output", type=Path, help="new .nds or .xdelta file, otherwise verify in memory")
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--patch-from-136", type=Path, metavar="GAME")
    sources.add_argument("--patch-from-usa", type=Path, metavar="GAME")
    parser.add_argument("--rompatcher", type=Path, help="pinned RomPatcher.js Git checkout")
    args = parser.parse_args()
    output = args.output
    old = args.patch_from_136 or args.patch_from_usa
    if (old or args.rompatcher) and not (old and args.rompatcher and output):
        parser.error("use an update source with --rompatcher and --output")
    suffix = ".xdelta" if old else ".nds"
    if output and (output.suffix != suffix or output.exists() or output.is_symlink()):
        parser.error("choose a new " + suffix + " file")
    if old:
        old = old.absolute()
        source = previous(args.language, old) if args.patch_from_136 else original(args.language, old)
    candidate = build(args.base.read_bytes(), args.language, args.charmap, battle_cxx17=args.battle_cxx17)
    expected = sha(candidate)
    if output:
        data = verified_patch(args.language, old, source, candidate, args.rompatcher) if old else candidate
        write_new(output, data, sha(data))
        if old:
            print(output.name, len(data), sha(data))
    print(args.language, len(candidate), expected)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
