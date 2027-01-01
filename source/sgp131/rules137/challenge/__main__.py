"""Verify the 1.3.7 Challenge build or write an image, clean-US patch or 1.3.6 update."""
import argparse
import json
import os
from pathlib import Path
import tempfile

from . import TARGETS, build
from sgp12.rom import sha


def previous(language, path=None):
    """Keep the original file and language bound to the 1.3.6 manifest."""
    from distribution import pack

    data = (pack.HERE / 'game-1.3.6.json').read_bytes()
    if sha(data) != 'e4023ad124853d3f9b7985cf30e32f52bc2007bd8907c1b3abca357eb82e6ed2':
        raise ValueError('unexpected 1.3.6 manifest')
    row = dict(json.loads(data)['targets'][language], id='plus-1.3.6-' + language.lower())
    if path is not None:
        pack.verify_file(path, row)
    return row


def original(language, path=None):
    """All five translations use the same unmodified USA Rev. 0 source."""
    from distribution import pack

    cfg = pack.config(pack.HERE / 'release-1.3.7.json')
    if 'clean-us' not in cfg['routes_by_target'][language]:
        raise ValueError('no original route for ' + language)
    row, = (r for r in cfg['sources'] if r['id'] == 'clean-us')
    if (row['bytes'] != 134217728 or
            row['sha256'] != '65f02a56842b75aa92d775d56d657a56fe3fa993550b04dc20704ab82d760105'):
        raise ValueError('unexpected original image contract')
    if path is not None:
        pack.verify_file(path, row)
    return row


def verified_patch(language, old, source, candidate, checkout):
    """Use the packaging pipeline without changing any distribution targets."""
    from distribution import pack

    target = dict(bytes=len(candidate), sha256=TARGETS[language])
    pack.verify_bytes(candidate, target)
    revision = pack.config(pack.HERE / 'release-1.3.7.json')['rompatcher_commit']
    with tempfile.TemporaryDirectory() as name, pack.pinned_git_snapshot(checkout, revision) as decoder:
        work = Path(name)
        game = work / 'candidate.nds'
        game.write_bytes(candidate)
        paths = {source['id']: old, 'target-' + language: game}
        delta = pack._verified_route(source, target, paths, language, work, decoder, 'node', 'xdelta3')
        pack.verify_file(old, source)
        return delta


def write_new(output, data, expected):
    """Make only a complete file visible and never replace another writer's output."""
    with tempfile.TemporaryDirectory(dir=output.parent) as name:
        pending = Path(name) / 'pending'
        pending.write_bytes(data)
        if sha(pending.read_bytes()) != expected:
            raise ValueError('output readback failed')
        os.link(pending, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('language', choices=sorted(TARGETS))
    parser.add_argument('base', type=Path, help='unmodified 1.3.7 base for the selected language')
    parser.add_argument('charmap', type=Path)
    parser.add_argument('--battle-cxx17', action='store_true',
                        help='link the ARM9 battle hooks with C++17 and verify them against C11')
    parser.add_argument('--output', type=Path, help='new .nds or .xdelta file, otherwise verify in memory')
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument('--patch-from-136', type=Path, metavar='GAME',
                         help='create a direct update from the matching 1.3.6 game')
    sources.add_argument('--patch-from-usa', type=Path, metavar='GAME',
                         help='create a patch from the original HeartGold USA Rev. 0 game')
    parser.add_argument('--rompatcher', type=Path, help='pinned RomPatcher.js Git checkout for patch verification')
    args = parser.parse_args()
    output = args.output
    old = args.patch_from_136 or args.patch_from_usa
    if (old or args.rompatcher) and not (old and args.rompatcher and output):
        parser.error('use --patch-from-136 or --patch-from-usa with --rompatcher and --output')
    suffix = '.xdelta' if old else '.nds'
    if output and (output.suffix != suffix or output.exists() or output.is_symlink()):
        parser.error('choose a new ' + suffix + ' file')
    if old:
        old = old.absolute()
        source = original(args.language, old) if args.patch_from_usa else previous(args.language, old)
    candidate = build(args.base.read_bytes(), args.language, args.charmap,
                      battle_cxx17=args.battle_cxx17)
    if output:
        data, expected = candidate, TARGETS[args.language]
        if old:
            data = verified_patch(args.language, old, source, candidate, args.rompatcher)
            expected = sha(data)
        write_new(output, data, expected)
        if old:
            print(output.name, len(data), expected)
    print(args.language, len(candidate), sha(candidate))


if __name__ == '__main__':
    main()
