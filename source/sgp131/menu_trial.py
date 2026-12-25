"""Build or verify one private timing trial against the measured 1.3.5 image.

This is deliberately outside update.py and distribution. The input folder
has LANG.nds. A trial owns a new directory, without a release manifest.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import tempfile

from sgp12.rom import sha, sha_file
from . import bag_pockets, menu_patch, menu_reads, ui_compile, update
from .menu_patch import FEATURES, apply, ordered, readback, select


MANIFEST = Path(__file__).resolve().parent / 'data/menu-trial-1.3.5.json'
MANIFEST_SHA = 'd4728ea65c1f24846e2a0bcd1f5ff871428435fd204c317e53534839b281fe4a'
STATUS = 'trial-not-for-release'


def references():
    data = MANIFEST.read_bytes()
    if sha(data) != MANIFEST_SHA:
        raise ValueError('This trial requires the measured 1.3.5 manifest')
    return json.loads(data)['targets']


def authenticate(data, expected):
    if len(data) != expected['bytes'] or sha(data) != expected['sha256']:
        raise ValueError('Wrong language, damaged image or different build')


def save(out, language, data, receipt):
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp)
        rom = folder / (language + '.nds')
        rom.write_bytes(data)
        if sha_file(rom) != receipt['targets'][language]['sha256']:
            raise ValueError('Trial write did not match the verified target')
        info = folder / 'trial.json'
        info.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
        out.mkdir(mode=0o700)
        # Exclusive links on the same volume. Publish the receipt last.
        try:
            os.link(rom, out / rom.name)
            try:
                os.link(info, out / info.name)
            except OSError:
                (out / rom.name).unlink()
                raise
        except OSError:
            if not any(out.iterdir()):
                out.rmdir()
            raise


def compose(before, language, features, scratch, *, after=None):
    target = references()[language]
    authenticate(before, target)
    features = select(features)
    parts = {}
    if menu_reads.MODES.intersection(features):
        parts['bridge'] = ui_compile.compile_payloads(update.CONFIG, scratch, successor=True)['bridge']
        parts['readers'] = menu_reads.compile_readers(scratch)
    if 'pockets' in features:
        parts['pockets'] = bag_pockets.compile_pockets(scratch)
    after, summary = menu_patch.install(before, features, parts, after=after)
    receipt = dict(schema=1, status=STATUS, base='1.3.5', manifest=MANIFEST_SHA,
                   source_sha256=target['sha256'], features=list(features), edits=summary,
                   targets={language:dict(bytes=len(after), sha256=sha(after))})
    return after, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build', 'verify'))
    parser.add_argument('inputs', type=Path)
    parser.add_argument('trial', type=Path)
    parser.add_argument('--language', required=True, choices=sorted(references()))
    parser.add_argument('--features', nargs='+', choices=FEATURES, default=FEATURES)
    args = parser.parse_args()
    build = args.action == 'build'
    if build and (args.trial.exists() or args.trial.is_symlink()):
        parser.error('Choose a new private trial folder')
    lang = args.language
    name = lang + '.nds'
    if build and shutil.disk_usage(args.trial.parent).free < 10*1024**3 + references()[lang]['bytes']:
        parser.error('Allow 10 GiB of free space after the trial')
    with tempfile.TemporaryDirectory(dir=args.trial.parent) as folder:
        result, receipt = compose((args.inputs/name).read_bytes(), lang, args.features,
                                  Path(folder), after=None if build else (args.trial/name).read_bytes())
    if build:
        save(args.trial, lang, result, receipt)
    elif json.loads((args.trial/'trial.json').read_text(encoding='utf-8')) != receipt:
        raise ValueError('Mismatched selection or trial receipt')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
