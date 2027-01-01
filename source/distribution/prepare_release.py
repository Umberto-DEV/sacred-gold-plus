"""Stage a new five-language release or an explicitly partial English preview.

Use PYTHONPATH=source:source/distribution from the repository root. This command
does not publish, install, or change any tracked contract or public guide.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

from pypdf import PdfReader

if __package__:
    from . import download_inputs, pack, player_package, recovery, updater_history
    from .release_series import R1, STAGED, predecessor, publication_counts, primary_sources, retired_sources
else:
    # Standalone execution also needs the sibling source packages.
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import download_inputs
    import pack
    import player_package
    import recovery
    import updater_history
    from release_series import R1, STAGED, predecessor, publication_counts, primary_sources, retired_sources

from distribution import illustrated_guides, reference_docs
from localization import cheats


def pin(path):
    return dict(name=path.name, bytes=path.stat().st_size, sha256=pack.digest(path))


def write_json(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def release_notes(version):
    if version not in STAGED:
        raise ValueError('Unreviewed release')
    sources, routes = publication_counts(version)
    base = 'https://github.com/Umberto-DEV/sacred-gold-plus/raw/refs/tags'
    values = dict(VERSION=version, RELEASE_TAG=version, IMAGE_BASE_URL=f'{base}/{version}/images',
                  PREVIOUS_VERSION=R1[R1.index(version) - 1], SOURCES=sources, ROUTES=routes,
                  PLUS_SOURCES=sources - len(set(primary_sources(version).values())))
    # Keep the published pages reproducible, including their original controls.
    historical = version in ('1.3.5', '1.3.6')
    values['CONTINUATION'] = ('an independent fan continuation of Sacred Gold Plus' if historical
                              else '@Umberto-DEV’s independent continuation of NefariousnessNo3436’s Sacred Gold Plus')
    values['MAINTENANCE'] = 'Some bugs fixed.' if historical else 'Bug fixes'
    values['HIGHLIGHTS'] = ''
    values['HISTORICAL_FIXES'] = ''
    if historical:
        values['OPTIONS_FEATURES'] = (
            '- **Grouped settings:** open Options and use L/R to jump between Game, Plus and Shiny. '
            'Press Y for help and X to apply. Manage difficulty, wild levels, Pokémon motion, NPC smoothing, '
            'Wi-Fi connection slot selection and shiny profiles. Apply confirms Plus edits; cancelling '
            'retains the previous settings.'
        )
        values['HISTORICAL_FIXES'] = (
            '- **Text and gameplay corrections:** over 200 English/Italian text fixes, Pokédex search repairs, '
            'corrected move names and dialogue, and fixes for item pickups, Bag handling and battle sprite copies.\n'
        )
    else:
        values['OPTIONS_FEATURES'] = (
            '- **Options and Guide.** Use L and R to switch between the three Options pages. '
            'Press Y for help and A to apply changes from the list. Save in-game to keep permanent settings. '
            'Menu color changes both Options and the Guide. Preview all 20 message frames on the Touch Screen. '
            'Your chosen frame also surrounds Guide articles. Press START on the stats page '
            'of a Pokémon’s Summary for three short Guide pages about IVs and EVs.\n'
            '- **PC Boxes.** In Move Pokémon, you can change direction sooner while carrying a Pokémon. '
            'Switching Boxes from the Box name is quicker, too.'
        )
    values['FIELD_FEATURES'] = (
        '- **A clearer view on the road and indoors.** The next stretch of road loads earlier as you ride '
        'north from Route 34 into Goldenrod City. The camera also adjusts in the Department Store basement, '
        'the Tunnel warehouse and on two floors of the Olivine Lighthouse.\n'
        '- **Field moves.** When your following Pokémon uses Surf, it can step around you on a clear shore. '
        'Your trainer’s feet line up with the field view as you land after Fly.\n'
        if version in ('1.3.6', '1.3.7') else ''
    )
    if version == '1.3.7':
        values['HIGHLIGHTS'] = (
            f'\n**New in {version}**\n\n'
            'Try Challenge battles, choose your own EV and IV rules, reuse TMs or double your walking '
            'and running speed. Hold Up or Down to scroll faster through Options and the Guide. '
            'You can keep playing your current save.\n'
        )
        values['FIELD_FEATURES'] += (
            '- **First setup.** Choose your rules before Professor Oak’s introduction or when you '
            'continue a save without Plus settings. Press Y for details. Close the help with A, B or Y. '
            'In the list, press A to apply your choices or B to discard '
            'them. Save in-game to keep your settings. You can change them later in Options.\n'
            '- **EVs and IVs.** '
            'Choose Custom for perfect IVs on your starter before you receive it, on future regular '
            'catches, or on both. You can also stop EV gains or give opposing story Trainers perfect '
            'IVs, zero EVs or both. '
            'Your current Pokémon keep their IVs and EVs.\n'
            '- **Challenge.** In regular story battles, both sides and your partners use 31 IVs and '
            '0 EVs in every stat. Existing Pokémon keep their stored stats outside battle. '
            'EV gains stop. A starter or regular catch obtained in Challenge keeps its perfect IVs '
            'even after you switch back.\n'
            '- **TMs and HMs.** Original uses up one TM when you teach a move. '
            'Choose Custom for reusable TMs and field moves without teaching HMs. '
            'You still need the HM, the Badge and a valid location. Select HM02 in the Bag and choose Fly.\n'
            '- **Walk speed.** Choose Hold R or Fast in Options for this session. Walk or run straight '
            'for a few steps to reach double speed. Keep R pressed in Hold R mode. Fast works without R. '
            'After a door or menu, release the D-pad and press again. '
            'Battles, cycling, Surf, dialogue and music stay at normal speed.\n'
            '- **Optional cheats for wild Pokémon.** Read `Cheats/README.txt` before using the '
            '25 nature codes. Enable just one before the encounter and leave shiny, gender and PID codes off.\n'
        )
    text = (pack.HERE / 'RELEASE-NOTES-TEMPLATE.md').read_text(encoding='utf-8')
    for key, value in values.items():
        text = text.replace('{{' + key + '}}', str(value))
    if ('{{' in text or '}}' in text or '<language>' in text
            or text.count('## Latest update\n') != 1
            or text.partition('## Latest update\n')[2].strip() != values['MAINTENANCE']):
        raise ValueError('Release template is incomplete')
    url = f'https://github.com/Umberto-DEV/sacred-gold-plus/releases/download/{version}/Sacred-Gold-Plus-{version}.zip'
    if text.count('/releases/download/') != 1 or f']({url})' not in text:
        raise ValueError('Expected one multilingual download for this release')
    for locale in primary_sources(version):
        for name in (f'Installation-{version}-{locale}.pdf', player_package.primary_patch_name(locale, version)):
            if f'`{name}`' not in text:
                raise ValueError('Missing literal player filename in release notes: ' + name)
    return text


def successor(version, game):
    """Reuse approved inputs only. Never inherit news, receipts or acceptance claims."""
    if version not in STAGED or game.get('schema') != 1 or game.get('version') != version:
        raise ValueError('Expected an admitted successor and its matching game manifest')
    cfg = pack.config(predecessor(version))
    previous, targets = cfg['version'], game.get('targets')
    if previous != R1[R1.index(version) - 1] or not isinstance(targets, dict) or set(targets) != set(cfg['targets']):
        raise ValueError('Wrong predecessor or missing game target')
    cfg.pop('composed_updaters', None)
    cfg.pop('predecessor_archive', None)
    retired = retired_sources(version)
    cfg['sources'] = [row for row in cfg['sources'] if row['id'] not in retired]
    for routes in cfg['routes_by_target'].values():
        routes[:] = [key for key in routes if key not in retired]
    for locale, old in cfg['targets'].items():
        target = targets[locale]
        if (not pack._content_pin(target) or target['sha256'] == old['sha256']
                or target.get('name') != f'Sacred Gold Plus {version} {locale}.nds'):
            raise ValueError('Missing or outdated target identity: ' + locale)
        key = f'plus-{previous}-{locale.lower()}'
        cfg['sources'].append(dict(id=key, label=old['name'].removesuffix('.nds'),
                                   sha256=old['sha256'], bytes=old['bytes']))
        for routes in cfg['routes_by_target'].values():
            routes.append(key)
        cfg['locales'][locale].update(documents=[], cheats=[])
    cfg.update(version=version, targets=targets, shared_documents=[], status='prepared-locally',
               open_gates=['Runtime, save compatibility and device acceptance are separate checks.'])
    player_package._validate_sources(cfg, set(pack.MULTILINGUAL_LOCALES))
    return cfg


def verify_inputs(cfg, paths, *, preview):
    required = {row['id']: row for row in cfg['sources']}
    required.update({'target-' + key: row for key, row in cfg['targets'].items()})
    if preview:
        required = {key: required[key] for key in ('clean-us', 'target-EN')}
    history = None if preview else updater_history.verification(cfg, paths)
    if 'published-package' in paths:
        for key in updater_history.replay_sources(cfg):
            del required[key]
        required['published-package'] = None
    elif history:
        for key in history['sources']:
            del required[key]
        required['previous-package'] = history['archive']
    missing = {key for key in required if key not in paths or not paths[key].is_file()}
    if missing or paths.keys() - required.keys():
        raise ValueError('Missing inputs: ' + ', '.join(sorted(missing)) +
                         '. Unexpected inputs: ' + ', '.join(sorted(paths.keys() - required.keys())))
    for key, row in required.items():
        if key not in ('previous-package', 'published-package'):  # verification() hashes the archive before reading it
            pack.verify_file(paths[key], row)
    return history


@contextmanager
def staging(output):
    """Expose the directory only after every requested operation succeeds."""
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.sgp-stage-', dir=output.parent) as tmp:
        stage = Path(tmp) / 'prepared'
        stage.mkdir(mode=0o700)
        yield stage
        if output.exists() or output.is_symlink():
            raise FileExistsError(output)
        stage.rename(output)


def check_pdf(path, cfg):
    """Reopen each manual and check the visible identity on localized pages."""
    reader = PdfReader(path)
    version = cfg['version']
    if not reader.pages or version not in (reader.metadata.title or ''):
        raise ValueError('Missing PDF pages or version: ' + path.name)
    if path.name.startswith(('Installation-', 'Whats-New-')):
        text = ''.join(''.join(page.extract_text() for page in reader.pages).split())
        required = [version]
        if path.name.startswith('Installation-'):
            primary = primary_sources(version)[path.parent.name]
            original = next(row for row in cfg['sources'] if row['id'] == primary)
            required.extend([original['sha256'], cfg['targets'][path.parent.name]['sha256'],
                             str(sum(map(len, cfg['routes_by_target'].values())))])
        if any(value not in text for value in required):
            raise ValueError('Wrong PDF identity or update count: ' + path.name)
    return len(reader.pages)


def render(stage, cfg, paths, args):
    notes = illustrated_guides.read_location_notes(args.location_notes)
    pages = {}
    for locale in (('EN',) if args.preview_en else pack.MULTILINGUAL_LOCALES):
        destination = stage / 'guides' / locale
        candidate = paths['target-' + locale].read_bytes()
        retail = paths[primary_sources(cfg['version'])[locale]].read_bytes()
        docs = reference_docs.render_player_documents(locale, candidate, retail, args.charmap, cfg, destination)
        codes = cheats.generate(locale, candidate, destination / 'Cheats', contract=cfg)
        cfg['locales'][locale].update(documents=list(map(pin, docs)), cheats=list(map(pin, codes)))
        if locale == 'EN':
            shared = illustrated_guides.render_current_guides(
                candidate, retail, args.charmap, cfg, pack.HERE.parents[1] / 'guides/originals',
                stage / 'shared', location_notes=notes, guide_image=args.guide_image, guide_sha256=args.guide_sha256)
            expected = [f'{key}-{cfg["version"]}-EN.pdf' for key in illustrated_guides.TITLES]
            if sorted(p.name for p in shared) != sorted(expected):
                raise ValueError('Missing or extra shared guide')
            cfg['shared_documents'] = []
            for name in expected:
                path = (stage / 'shared' / name).rename(destination / name)
                cfg['shared_documents'].append(pin(path))
                docs.append(path)
            (stage / 'shared').rmdir()
        for path in docs:
            pages[path.name] = check_pdf(path, cfg)
        del candidate, retail
    return pages


def audit_archive(path, cfg, asset):
    """Check the closed ZIP against its receipt, inventory and direct update graph."""
    pack.verify_file(path, asset)
    root = 'Sacred Gold Plus ' + cfg['version'] + '/'
    sources = {row['id']: row for row in cfg['sources']}
    with zipfile.ZipFile(path) as archive:
        def read(name):
            return json.loads(archive.read(root + name))

        def inventory_at(prefix):
            raw = archive.read(root + prefix + 'CONTENTS.json')
            index = json.loads(raw)
            reserved = {'CONTENTS.json', 'SHA256SUMS'}
            actual = {name.removeprefix(root + prefix) for name in names if name.startswith(root + prefix)}
            if (index['version'] != cfg['version'] or index['package_revision'] != cfg['package_revision']
                    or set(index['files']) != actual - reserved):
                raise ValueError('Wrong ZIP inventory: ' + prefix)
            hashes = {key: value['sha256'] for key, value in index['files'].items()}
            hashes['CONTENTS.json'] = hashlib.sha256(raw).hexdigest()
            sums = ''.join(f'{digest}  {key}\n' for key, digest in sorted(hashes.items()))
            if archive.read(root + prefix + 'SHA256SUMS') != sums.encode():
                raise ValueError('Wrong ZIP checksums: ' + prefix)
            return index['files']

        if recovery.base_version(cfg['version']):
            recovery.check_layout(archive, cfg)
        names = archive.namelist()
        pack.member_names(names)
        if (len(names) != asset['members'] or not all(name.startswith(root) for name in names)
                or any(name.lower().endswith(('.sav', '.nds', '.apk', '.dsv', '.bios')) for name in names)):
            raise ValueError('Wrong ZIP inventory')
        inventory = inventory_at('')
        for name, row in inventory_at('Optional-Updaters/').items():
            if inventory['Optional-Updaters/' + name] != row:
                raise ValueError('Wrong nested inventory: ' + name)
        for name, row in inventory.items():
            with archive.open(root + name) as stream:
                if (archive.getinfo(root + name).file_size != row['bytes']
                        or hashlib.file_digest(stream, 'sha256').hexdigest() != row['sha256']):
                    raise ValueError('Wrong ZIP contents: ' + name)
        manifest = read('Optional-Updaters/manifest.json')
        if (manifest['version'] != cfg['version'] or manifest['rompatcher_commit'] != cfg['rompatcher_commit']
                or manifest['targets'] != cfg['targets'] or manifest['routes_by_target'] != cfg['routes_by_target']
                or manifest['routes'] != asset['routes'] or asset['routes'] != sum(map(len, cfg['routes_by_target'].values()))
                or manifest['primary_sources'] != primary_sources(cfg['version'])
                or manifest.get('composed_updaters') != cfg.get('composed_updaters')
                or manifest['decoders'] != ['xdelta3', 'RomPatcher.js']):
            raise ValueError('Wrong updater manifest')
        for locale, row in cfg['locales'].items():
            folder = row['folder'] + '/'
            prefix = 'Optional-Updaters/' + folder
            routes = read(prefix + 'manifest.json')
            if (routes['target'] != cfg['targets'][locale] or routes['language'] != locale
                    or any(routes[k] != manifest[k] for k in ('version', 'decoders', 'rompatcher_commit'))
                    or [r['source'] for r in routes['patches']] != [sources[k] for k in cfg['routes_by_target'][locale]]):
                raise ValueError('Wrong update inputs: ' + locale)
            for patch in routes['patches']:
                key = patch['source']['id']
                name = 'Patch/' + player_package.updater_patch_name(locale, key, cfg['version'])
                current = {k: patch[k] for k in ('bytes', 'sha256')}
                if patch['file'] != name or inventory[prefix + name] != current:
                    raise ValueError('Wrong route: ' + name)
                if key == primary_sources(cfg['version'])[locale]:
                    primary = 'Patch/' + player_package.primary_patch_name(locale, cfg['version'])
                    if inventory[folder + primary] != current:
                        raise ValueError('Wrong primary patch: ' + locale)
            for directory, pins in ((folder, row['documents']), (folder + 'Cheats/', row['cheats']),
                                    ('Originals/', cfg['shared_documents'] if locale == 'EN' else [])):
                for expected in pins:
                    if inventory[directory + expected['name']] != {k: expected[k] for k in ('bytes', 'sha256')}:
                        raise ValueError('Wrong package file: ' + expected['name'])


def package(stage, cfg, args):
    version = cfg['version']
    contract = stage / f'release-{version}.json'
    write_json(contract, cfg)
    pack.config(contract)
    asset, = pack.build(args.inputs, args.references, stage / 'guides', stage / 'package',
                        args.rompatcher, contract=contract)
    path = stage / 'package' / asset['file']
    audit_archive(path, cfg, asset)
    delivery = dict(schema=1, bytes=asset['bytes'], sha256=asset['sha256'],
                    url=f'https://github.com/Umberto-DEV/sacred-gold-plus/releases/download/{version}/{path.name}',
                    files=[dict(row, member=f'Sacred Gold Plus {version}/Developer-Inputs/{row["name"]}')
                           for row in cfg['developer_inputs']])
    delivery_path = stage / 'build-input-delivery.json'
    write_json(delivery_path, delivery)
    with tempfile.TemporaryDirectory(dir=stage) as tmp:
        trusted = download_inputs.load_delivery(delivery_path)
        download_inputs.extract_inputs(path, Path(tmp), trusted)
        if recovery.base_version(version):
            usa = Path(json.loads(args.inputs.read_text())['clean-us'])
            updater_history.restore_targets(version, usa, path, Path(tmp) / 'previous', staged=(trusted, cfg))
    return asset


def prepare(args):
    version = args.version
    cfg = successor(version, json.loads((pack.HERE / f'game-{version}.json').read_text()))
    if args.preview_en:
        paths = {'clean-us': args.retail, 'target-EN': args.candidate}
    else:
        paths = {key: Path(path) for key, path in json.loads(args.inputs.read_text()).items()}
    history = verify_inputs(cfg, paths, preview=args.preview_en)
    if history:
        cfg['composed_updaters'] = history
    elif not args.preview_en:
        cfg['predecessor_archive'] = updater_history.archive_pin(version, R1[R1.index(version) - 1])
    if not args.preview_en:
        player_package.developer_members(args.references, cfg)
    with staging(args.output) as stage:
        reserve = (1 if args.preview_en else 3) * 1024**3
        if shutil.disk_usage(stage).free < download_inputs.MIN_FREE_BYTES + reserve:
            raise ValueError('Insufficient storage to retain 10 GiB free')
        pages = render(stage, cfg, paths, args)
        report = dict(version=version, mode='preview-en' if args.preview_en else 'package',
                      sources=len(cfg['sources']), expected_routes=publication_counts(version)[1],
                      pdf_pages=pages, targets={key: row for key, row in cfg['targets'].items()
                                               if not args.preview_en or key == 'EN'},
                      cheat_files=sum(len(row['cheats']) for row in cfg['locales'].values()))
        if args.guide_image:
            report['guide_sha256'] = args.guide_sha256
        if not args.preview_en:
            if history:
                report['composed_updaters'] = history
            report['asset'] = package(stage, cfg, args)
            (stage / 'release.md').write_text(release_notes(version), encoding='utf-8')
        write_json(stage / 'report.json', report)
    return report


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('version', choices=STAGED)
    cli.add_argument('--preview-en', action='store_true', help='English PDFs and cheats only, no ZIP or release contract')
    for key in ('candidate', 'retail', 'inputs', 'references', 'rompatcher', 'location-notes', 'guide-image'):
        cli.add_argument('--' + key, type=Path)
    cli.add_argument('--guide-sha256')
    cli.add_argument('--charmap', required=True, type=Path)
    cli.add_argument('--output', required=True, type=Path)
    args = cli.parse_args(argv)
    english = (args.candidate, args.retail)
    full = (args.inputs, args.references, args.rompatcher)
    if args.preview_en and (not all(english) or any(full)):
        cli.error('English preview requires --candidate and --retail instead of package inputs')
    if not args.preview_en and (not all(full) or any(english)):
        cli.error('Full build requires --inputs, --references and --rompatcher')
    try:
        print(json.dumps(prepare(args), indent=2))
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as exc:
        cli.exit(2, 'REFUSED: ' + str(exc) + '\n')


if __name__ == '__main__':
    main()
