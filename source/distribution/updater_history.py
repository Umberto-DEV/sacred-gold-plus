"""Compose one-step Plus updates through the preceding published archive.

An uncompressed default-table VCDIFF file uses only ADD, RUN and COPY.
Its instructions and addresses are independent of source contents. Source
bytes copied by a verified older updater are known from the corresponding
output bytes. Never represent a projection as the historical game itself.
"""
from contextlib import contextmanager
import json
from pathlib import Path
import tempfile
import zipfile

if __package__:
    from . import download_inputs, pack, recovery
    from .release_series import R1, STAGED, predecessor
else:
    import download_inputs
    import pack
    import recovery
    from release_series import R1, STAGED, predecessor


def composed_ids(required, provided, old):
    missing = required - provided
    eligible = {s['id'] for s in old['sources'] if s['id'].startswith('plus-')}
    if not missing or missing - eligible or provided - required != {'previous-package'}:
        raise ValueError('Only older Plus inputs may use the previous package')
    return sorted(missing)


def validate_receipt(cfg):
    """Only recorded, older Plus sources may be carried by a release ZIP."""
    if 'composed_updaters' not in cfg and 'predecessor_archive' not in cfg:
        return
    version = cfg['version']
    if version not in STAGED:
        raise ValueError('Predecessor archives are only supported on staged releases')
    archive = cfg.get('predecessor_archive')
    if 'composed_updaters' in cfg:
        proof = cfg['composed_updaters']
        if ('predecessor_archive' in cfg or not isinstance(proof, dict)
                or set(proof) != {'method', 'sources', 'archive'}
                or proof['method'] != 'xdelta3-merge-two-projections'):
            raise ValueError('Invalid updater proof')
        keys = proof['sources']
        old = json.loads(predecessor(version).read_text())
        eligible = {s['id'] for s in old['sources'] if s['id'].startswith('plus-')}
        if (not isinstance(keys, list) or not keys or not all(isinstance(k, str) for k in keys)
                or keys != sorted(set(keys)) or set(keys) - eligible):
            raise ValueError('Invalid composed updater sources')
        archive = proof['archive']
    if (not download_inputs._pin(archive) or set(archive) != {'version', 'bytes', 'sha256'}
            or archive['version'] != R1[R1.index(version) - 1]):
        raise ValueError('Invalid predecessor archive identity')


def archive_pin(version, previous):
    """Use the tracked delivery when staging, its frozen receipt when replaying."""
    published = pack.HERE / f'release-{version}.json'
    if published.exists():
        contract = json.loads(published.read_text())
        validate_receipt(contract)
        pin = contract.get('composed_updaters', {}).get('archive', contract.get('predecessor_archive'))
        if contract['version'] != version or not pin or pin['version'] != previous:
            raise ValueError('Missing or inconsistent published predecessor pin')
        return pin
    delivery = download_inputs.load_delivery()
    if not delivery['url'].endswith(f'/{previous}/Sacred-Gold-Plus-{previous}.zip'):
        raise ValueError('Expected the published predecessor delivery')
    return dict(version=previous, bytes=delivery['bytes'], sha256=delivery['sha256'])


def published_pin(version):
    """After rotation the successor contract pins this exact ZIP."""
    index = R1.index(version)
    delivery = download_inputs.load_delivery()
    if delivery['url'].endswith(f'/{version}/Sacred-Gold-Plus-{version}.zip'):
        return delivery
    if index + 1 < len(R1):
        successor = R1[index + 1]
        if (pack.HERE / f'release-{successor}.json').exists():
            return archive_pin(successor, version)
    return None


def replay_sources(cfg):
    """Rebuild USA and the immediate predecessor routes from complete inputs."""
    base = recovery.base_version(cfg['version'])
    if not base:
        raise ValueError('Release does not support replay')
    return {s['id'] for s in cfg['sources'] if s['id'].startswith('plus-')
            and not s['id'].startswith(f'plus-{base}-')}


def verification(cfg, paths):
    if 'published-package' in paths:
        version = cfg['version']
        base = recovery.base_version(version)
        if not base:
            raise ValueError('Release does not support replay')
        present = {'clean-us', 'published-package'}
        for locale in pack.MULTILINGUAL_LOCALES:
            present.update(('target-' + locale, f'plus-{base}-{locale.lower()}'))
        if set(paths) != present:
            raise ValueError('Replay needs the published ZIP, USA and both five-language sets')
        pin = published_pin(version)
        if not pin:
            raise ValueError('Missing published delivery for ' + version)
        pack.verify_file(paths['published-package'], pin)
        released = pack.config(pack.HERE / f'release-{version}.json')
        if any(cfg[key] != released[key] for key in ('version', 'targets', 'sources', 'routes_by_target')):
            raise ValueError('Replay differs from the published update graph')
        return released.get('composed_updaters')
    if 'previous-package' not in paths:
        return None
    if cfg['version'] not in STAGED:
        raise ValueError('Historical contracts require complete inputs')
    old = pack.config(predecessor(cfg['version']))
    required = {s['id'] for s in cfg['sources']} | {'target-' + k for k in cfg['targets']}
    keys = composed_ids(required, set(paths), old)
    archive = archive_pin(cfg['version'], old['version'])
    pack.verify_file(paths['previous-package'], archive)
    return dict(archive=archive, sources=keys, method='xdelta3-merge-two-projections')


def copies(listing):
    """Read both instructions in each printdelta row. Offsets are absolute."""
    for line in listing.splitlines():
        fields = line.split()
        if not fields or not fields[0].isdigit():
            continue
        position = int(fields[0])
        parts = fields[2:]
        while parts:
            op, size, *parts = parts
            count = int(size)
            if count <= 0:
                raise ValueError('Invalid VCDIFF instruction size')
            if op.startswith('CPY_'):
                address, *parts = parts
                if address[:2] not in ('S@', 'T@') or not address[2:].isdigit():
                    raise ValueError('Invalid VCDIFF address')
                if address.startswith('S@'):
                    yield position, int(address[2:]), count
            elif op not in ('ADD', 'RUN'):
                raise ValueError('Invalid VCDIFF instruction')
            position += count


@contextmanager
def probes(patch, published, length, work, xdelta):
    """Fill every unobserved position with two distinct bytes."""
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        pair = [Path(tmp) / name for name in ('zero.bin', 'ones.bin')]
        original = published.read_bytes()
        left, right = bytearray(length), bytearray(b'\xff') * length
        for dst, src, count in copies(pack.run([xdelta, 'printdelta', patch])):
            if dst + count > len(original) or src + count > length:
                raise ValueError('VCDIFF copy outside the pinned file')
            left[src:src+count] = right[src:src+count] = original[dst:dst+count]
        pair[0].write_bytes(left)
        pair[1].write_bytes(right)
        del original, left, right
        yield pair


def check_coverage(delta, pair, xdelta):
    """Reject even a single new read outside the older patch's source ranges."""
    left, right = (file.read_bytes() for file in pair)
    for _, src, count in copies(pack.run([xdelta, 'printdelta', delta])):
        if src + count > len(left) or left[src:src+count] != right[src:src+count]:
            raise ValueError('Composed patch reads unproved source bytes')


def previous_delta(archive, old, source, locale):
    prefix = f"Sacred Gold Plus {old['version']}/Optional-Updaters/{old['locales'][locale]['folder']}/"
    manifest = json.loads(archive.read(prefix + 'manifest.json'))
    entry, = [row for row in manifest['patches'] if row['source'] == source]
    if (manifest['target'] != old['targets'][locale] or manifest['language'] != locale
            or manifest['version'] != old['version'] or manifest['rompatcher_commit'] != old['rompatcher_commit']
            or manifest['decoders'] != ['xdelta3', 'RomPatcher.js']):
        raise ValueError('Wrong predecessor updater manifest')
    raw = archive.read(prefix + entry['file'])
    pack.verify_bytes(raw, entry)
    return raw


def replay_routes(cfg, paths, work, snapshot, node, xdelta):
    """Authenticate published bytes independently of each projection's known ranges."""
    sources = {row['id']: row for row in cfg['sources']}
    verified = {}
    with zipfile.ZipFile(paths['published-package']) as archive, tempfile.TemporaryDirectory(dir=work) as tmp:
        recovery.check_layout(archive, cfg)
        patch = Path(tmp) / 'published.xdelta'
        for key in sorted(replay_sources(cfg)):
            for locale, target in cfg['targets'].items():
                raw = previous_delta(archive, cfg, sources[key], locale)
                patch.write_bytes(raw)
                with probes(patch, paths['target-' + locale], sources[key]['bytes'], work, xdelta) as pair:
                    for probe in pair:
                        pack.verify_delta(patch, probe, pack.digest(probe), target, work, snapshot, node, xdelta)
                verified[key, locale] = raw
    return verified


def verified_routes(cfg, paths, work, snapshot, node, xdelta):
    """Return composed patches and their already tested intermediate routes."""
    if 'published-package' in paths:
        return replay_routes(cfg, paths, work, snapshot, node, xdelta)
    receipt = cfg.get('composed_updaters')
    if not receipt:
        return {}
    old = pack.config(predecessor(cfg['version']))
    sources = {row['id']: row for row in cfg['sources']}
    verified = {}
    with zipfile.ZipFile(paths['previous-package']) as archive, tempfile.TemporaryDirectory(dir=work) as tmp:
        first, bridge = Path(tmp) / 'published.xdelta', Path(tmp) / 'bridge.xdelta'
        for key in receipt['sources']:
            # Prefer the same language to keep the size of the composed delta small.
            mid = next((k for k in old['targets'] if k.lower() in key.split('-')), 'EN')
            base = f"plus-{old['version']}-{mid.lower()}"
            first.write_bytes(previous_delta(archive, old, sources[key], mid))
            with probes(first, paths[base], sources[key]['bytes'], work, xdelta) as pair:
                hashes = {path: pack.digest(path) for path in pair}

                def verify(delta, target):
                    for path, digest in hashes.items():
                        pack.verify_delta(delta, path, digest, target, work, snapshot, node, xdelta)

                verify(first, old['targets'][mid])
                for locale, target in cfg['targets'].items():
                    if (base, locale) not in verified:
                        verified[base, locale] = pack._verified_route(
                            sources[base], target, paths, locale, work, snapshot, node, xdelta)
                    bridge.write_bytes(verified[base, locale])
                    direct = Path(tmp) / f'{locale}.xdelta'
                    pack.run([xdelta, 'merge', '-A', '-S', 'none', '-D', '-R', '-m', first, bridge, direct])
                    check_coverage(direct, pair, xdelta)
                    verify(direct, target)
                    verified[key, locale] = direct.read_bytes()
                    direct.unlink()
                print(f'{key}: all destinations verified via {base} with both projections', flush=True)
    return verified


def restore_targets(version, usa, package, output, xdelta='xdelta3', *, staged=None):
    """Build the five previous editions from one US dump, preserving existing files."""
    if version not in STAGED:
        raise ValueError('Expected a reviewed successor')
    old = pack.config(predecessor(version))
    source, = [s for s in old['sources'] if s['id'] == 'clean-us']
    pack.verify_file(usa, source)
    current = None
    base = recovery.base_version(version)
    if base:
        if staged is not None:
            pin, current = staged
            if (current['version'] != version
                    or not pin['url'].endswith(f'/{version}/Sacred-Gold-Plus-{version}.zip')):
                raise ValueError('Inconsistent staged release')
            pack.verify_file(package, pin)
        else:
            pin = published_pin(version)
            if pin and package.stat().st_size == pin['bytes'] and pack.digest(package) == pin['sha256']:
                pack.verify_file(package, pin)
                current = pack.config(pack.HERE / f'release-{version}.json')
                if current['version'] != version:
                    raise ValueError('Inconsistent published release')
    if current is None:
        if staged is not None:
            raise ValueError('Unverified staged release')
        pack.verify_file(package, archive_pin(version, old['version']))
    output.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(package) as archive, tempfile.TemporaryDirectory(dir=output) as tmp:
        if current:
            recovery.check_layout(archive, current)
        patch = Path(tmp) / 'base.xdelta'
        for locale, target in old['targets'].items():
            dest = output / (locale + '.nds')
            if not dest.exists() and not dest.is_symlink():
                if current:
                    primary = previous_delta(archive, current, source, locale)
                    delta = archive.read(f'Sacred Gold Plus {version}/' + recovery.member(locale))
                    patch.write_bytes(recovery.recover(base, locale, primary, delta, output, xdelta))
                else:
                    patch.write_bytes(previous_delta(archive, old, source, locale))
                candidate = Path(tmp) / dest.name
                pack.run([xdelta, '-d', '-D', '-R', '-s', usa, patch, candidate])
                pack.verify_file(candidate, target)
                dest.hardlink_to(candidate)
                candidate.unlink()
            pack.verify_file(dest.resolve(strict=True), target)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Restore all five predecessor targets from HeartGold USA.')
    parser.add_argument('version', choices=STAGED, help='successor to build')
    for key in ('usa', 'previous-package', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    restore_targets(args.version, args.usa, args.previous_package, args.output)
