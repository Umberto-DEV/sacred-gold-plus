"""Recover the previous release from a supported player ZIP and an owned US dump."""
from pathlib import Path
import tempfile

if __package__:
    from . import pack
    from .release_series import R1, STAGED
else:
    import pack
    from release_series import R1, STAGED


# Index each set of clean-us patch identities by the release it reconstructs.
PATCHES = {
    '1.3.5': {
        'EN': (5443265, 'd14b7f2ee9ddddc050cae62cde65b1406e8232c33bc1a84a1d0f3db45f3b289e'),
        'IT': (15260302, 'bbc3c0467ba3db0a0bb13e82800578c02fa137751366db66cf94a5516c550587'),
        'FR': (8891892, '646d375d55e606d11e6392f6d0c828a2ab1ad09940c788dd2d2498a74dbb1aa6'),
        'ES': (8851970, 'b4235502388af70970ba809ce2b72da6cd9965feebb021e67d3de6fb0f10e3df'),
        'DE': (9237296, '6b7db3a3689d3a1314e20cd6cec6d1e4ef91edbdf3027fe0c3e9fbc49b2ee448'),
    },
    '1.3.6': {
        'EN': (5443119, '2c1139bfbec5417c2cf728f1ee515efeb25663bdc03902ee0982577c4ab36346'),
        'IT': (15260136, '10e3a30794af37897d5927503e423543a710c82652ecbccfabdeb8922feda2b3'),
        'FR': (8891747, '5041c4eb477525136a5b1c7efa093613c5d1fb201bc5929a1887142f03e6622f'),
        'ES': (8851824, 'b0394697b95f1256d502cab255e5b153fe2df9e0782c3de089499dff1c11464b'),
        'DE': (9237150, 'c346dec08d70a341637cb186d5158e39c2f3c236c6674e21b9650b37c64eec49'),
    },
}


def base_version(version):
    """Only reviewed releases can package or consume a recovery delta."""
    if version not in STAGED or version == '1.3.5':
        return None
    base = R1[R1.index(version) - 1]
    if base not in PATCHES or set(PATCHES[base]) != set(pack.MULTILINGUAL_LOCALES):
        raise ValueError('Missing recovery patch identities for ' + base)
    return base


def member(locale):
    return f'Developer-Recovery/{locale}.vcdiff'


def check_patch(base, path, locale):
    length, digest = PATCHES[base][locale]
    pack.verify_file(path, dict(bytes=length, sha256=digest))


def difference(base, locale, primary, usa, previous, work, xdelta):
    """No predecessor ZIP needed. Encode exactly the already published patch first."""
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        current, old, bridge = (Path(tmp) / s for s in ('current', 'old', 'bridge'))
        current.write_bytes(primary)
        encode = [xdelta, '-e', '-A', '-S', 'none', '-D', '-B', str(pack.MULTILINGUAL_SOURCE_WINDOW), '-s']
        pack.run([*encode, usa, previous, old])
        check_patch(base, old, locale)
        pack.run([*encode, current, old, bridge])
        delta = bridge.read_bytes()
        if recover(base, locale, primary, delta, work, xdelta) != old.read_bytes():
            raise ValueError('Recovery differs from the original patch')
        return delta


def recover(base, locale, primary, delta, work, xdelta):
    """Decode a patch-to-patch delta. Only the authenticated result may run on USA."""
    if len(delta) >= PATCHES[base][locale][0] or delta[:5] != bytes.fromhex('d6c3c40000'):
        raise ValueError('Invalid developer recovery delta')
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        current, old, bridge = (Path(tmp) / s for s in ('current', 'old', 'bridge'))
        current.write_bytes(primary)
        bridge.write_bytes(delta)
        pack.run([xdelta, '-d', '-D', '-R', '-s', current, bridge, old])
        check_patch(base, old, locale)
        return old.read_bytes()


def check_layout(archive, cfg):
    """Reject extra files even when their names also occur in the embedded inventory."""
    version = cfg['version']
    if not base_version(version):
        raise ValueError('Release does not support recovery')
    root = f'Sacred Gold Plus {version}/'
    expected = {'CONTENTS.json', 'SHA256SUMS', 'START-HERE.txt', 'Developer-Inputs/README.txt',
                'Originals/ABOUT-THESE-GUIDES.txt'}
    expected.update('Developer-Inputs/' + p['name'] for p in cfg['developer_inputs'])
    expected.update('Originals/' + p['name'] for p in cfg['shared_documents'])
    updates = {'CONTENTS.json', 'SHA256SUMS', 'README.txt', 'manifest.json'}
    for locale, row in cfg['locales'].items():
        folder = row['folder'] + '/'
        expected.add(member(locale))
        expected.add(folder + f'Patch/Sacred-Gold-Plus-{version}-{locale}.xdelta')
        expected.update(folder + p['name'] for p in row['documents'])
        expected.update(folder + 'Cheats/' + p['name'] for p in row['cheats'])
        for name in ('Credits-and-Licenses/ABOUT.txt', 'Credits-and-Licenses/LICENSE.txt'):
            expected.add(folder + name)
            updates.add(folder + name)
        updates.update((folder + 'README-Updater.txt', folder + 'manifest.json'))
        updates.update(folder + f'Patch/Sacred-Gold-Plus-{version}-{locale}-from-{key}.xdelta'
                       for key in cfg['routes_by_target'][locale])
    expected.update('Optional-Updaters/' + p for p in updates)
    names = archive.namelist()
    pack.member_names(names)
    if set(names) != {root + p for p in expected} or len(names) != len(expected):
        raise ValueError('Unexpected recovery package layout')
