"""Small, non-game proofs for composing an older published Plus updater."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock
import zipfile

if __package__:
    from . import pack, updater_history as history
else:
    import pack
    import updater_history as history


class HistoryTests(unittest.TestCase):
    def test_offsets_are_absolute_and_paired_instructions_are_both_counted(self):
        listing = """VCDIFF copy window offset:    20
  Offset Code Type1 Size1  @Addr1 + Type2 Size2 @Addr2
  000100 173 ADD 2 CPY_1 4 S@23
  000106 251 CPY_1 4 S@8 ADD 1
  000111 023 CPY_0 7 T@33
  000118 000 RUN 2
"""
        self.assertEqual(list(history.copies(listing)), [(102, 23, 4), (106, 8, 4)])
        for typo in ('S@-1', 'A@2', 'S@8 ODD 2'):
            with self.assertRaises(ValueError):
                list(history.copies(listing.replace('S@23', typo)))

    def test_only_older_plus_can_be_composed(self):
        cfg = pack.config(pack.HERE / 'release-1.3.4.json')
        sources = {i['id'] for i in cfg['sources']}
        required = sources | {'target-EN', 'plus-1.3.4-it'}
        paths = (required - {'plus-1.01'}) | {'previous-package'}
        self.assertEqual(history.composed_ids(required, paths, cfg), ['plus-1.01'])
        for key in ('clean-us', 'target-EN', 'plus-1.3.4-it'):
            with self.assertRaises(ValueError):
                history.composed_ids(required, paths - {key}, cfg)
        for keys in (paths | {'extra'}, paths | {'plus-1.01'}, paths - {'previous-package'}):
            with self.assertRaises(ValueError):
                history.composed_ids(required, keys, cfg)

    def test_receipt_rejects_bad_identity_and_ineligible_sources(self):
        pin = dict(version='1.3.4', bytes=1359114611, sha256='a'*64)
        valid = dict(archive=pin, method='xdelta3-merge-two-projections', sources=['plus-1.01'])
        history.validate_receipt(dict(version='1.3.5', composed_updaters=valid))
        for change in (dict(method='other'), dict(sources=[]), dict(sources=['clean-us']),
                       dict(sources=['plus-1.3.4-it']), dict(sources=['plus-1.01']*2),
                       dict(archive=dict(pin, version='1.3.3')), dict(archive=dict(pin, bytes=-1)),
                       dict(archive=dict(pin, sha256='bad'))):
            with self.subTest(change=change), self.assertRaises(ValueError):
                history.validate_receipt(dict(version='1.3.5', composed_updaters=dict(valid, **change)))
        with self.assertRaises(ValueError):
            history.validate_receipt(dict(version='1.3.4', composed_updaters=valid))

    def test_predecessor_pin_survives_delivery_rotation_with_complete_inputs(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(pack, 'HERE', Path(d)):
            pin = dict(version='1.3.4', bytes=1359114611, sha256='a'*64)
            contract = dict(version='1.3.5', predecessor_archive=pin)
            (Path(d) / 'release-1.3.5.json').write_text(json.dumps(contract))
            self.assertEqual(history.archive_pin('1.3.5', '1.3.4'), pin)
            with self.assertRaises(ValueError):
                history.archive_pin('1.3.5', '1.3.3')

    def test_published_pin_survives_delivery_rotation_and_rejects_a_wrong_version(self):
        newest = history.R1[-1]
        previous = history.R1[-2]
        pin = dict(version=previous, bytes=12345, sha256='1' * 64)
        delivery = dict(url=f'https://example.org/{newest}/Sacred-Gold-Plus-{newest}.zip',
                        bytes=45678, sha256='2' * 64)
        with (tempfile.TemporaryDirectory() as d, mock.patch.object(pack, 'HERE', Path(d)),
              mock.patch.object(history.download_inputs, 'load_delivery', return_value=delivery)):
            self.assertEqual(history.published_pin(newest), delivery)
            self.assertIsNone(history.published_pin(previous))
            contract = Path(d) / f'release-{newest}.json'
            contract.write_text(json.dumps(dict(version=newest, predecessor_archive=pin)))
            self.assertEqual(history.published_pin(previous), pin)
            contract.write_text(json.dumps(dict(version=newest, predecessor_archive=dict(pin, version=newest))))
            with self.assertRaises(ValueError):
                history.published_pin(previous)

    def test_replay_never_imports_the_five_immediate_predecessors(self):
        for version in history.STAGED[history.STAGED.index('1.3.6'):]:
            old = pack.config(history.predecessor(version))
            expected = {s['id'] for s in old['sources'] if s['id'].startswith('plus-')}
            inputs = old['sources'] + [dict(id=f"plus-{old['version']}-{lang.lower()}")
                                       for lang in old['targets']]
            self.assertEqual(history.replay_sources(dict(version=version, sources=inputs)), expected)

    def test_staged_recovery_checks_contract_and_delivery_versions_before_reading(self):
        version = '1.3.6'
        url = f'https://example.org/{version}/Sacred-Gold-Plus-{version}.zip'
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            usa = root / 'usa'
            usa.write_bytes(b'base')
            source = dict(id='clean-us', bytes=4, sha256=pack.digest(usa))
            output = root / 'output'
            for contract, location in (('1.3.5', url), (version, url.replace(version, '1.3.5'))):
                staged = (dict(url=location), dict(version=contract))
                with (mock.patch.object(pack, 'config', return_value=dict(sources=[source])),
                      self.assertRaisesRegex(ValueError, 'Inconsistent staged release')):
                    history.restore_targets(version, usa, root / 'missing', output, staged=staged)
                self.assertFalse(output.exists())

    def test_previous_manifest_and_patch_must_match(self):
        old = pack.config(pack.HERE / 'release-1.3.4.json')
        source = next(s for s in old['sources'] if s['id'] == 'plus-1.01')
        data = b'fixture'
        entry = dict(file='Patch/fixture.xdelta', source=source, bytes=len(data),
                     sha256=hashlib.sha256(data).hexdigest())
        manifest = dict(version=old['version'], language='EN', target=old['targets']['EN'],
                        rompatcher_commit=old['rompatcher_commit'], decoders=['xdelta3', 'RomPatcher.js'],
                        patches=[entry])
        prefix = 'Sacred Gold Plus 1.3.4/Optional-Updaters/EN-English/'
        for bad in (None, 'language', 'source', 'target', 'patch'):
            with self.subTest(bad=bad), zipfile.ZipFile(io.BytesIO(), 'w') as archive:
                row = dict(manifest)
                if bad in ('language', 'target'):
                    row[bad] = 'wrong'
                if bad == 'source':
                    row['patches'] = [dict(entry, source=dict(source, sha256='0'*64))]
                archive.writestr(prefix+'manifest.json', json.dumps(row))
                archive.writestr(prefix+entry['file'], b'corrupt' if bad == 'patch' else data)
                if bad:
                    with self.assertRaises(ValueError):
                        history.previous_delta(archive, old, source, 'EN')
                else:
                    self.assertEqual(history.previous_delta(archive, old, source, 'EN'), data)

    @unittest.skipUnless(shutil.which('xdelta3'), 'requires the native xdelta3 command')
    def test_known_source_survives_merge_and_unknown_read_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source, old, target = (root / name for name in ('source', 'old', 'target'))
            data = hashlib.shake_256(b'multi-window-test').digest(120000)
            source.write_bytes(data)
            old.write_bytes(data[:52000] + b'new' + data[80000:])
            target.write_bytes(b'changed' + old.read_bytes()[6:])
            first, second, direct = (root / name for name in ('first', 'second', 'direct'))
            def encode(a, b, delta):
                pack.run(['xdelta3', '-e', '-A', '-S', 'none', '-W', '16384', '-s', a, b, delta])
            encode(source, old, first)
            encode(old, target, second)
            pack.run(['xdelta3', 'merge', '-A', '-S', 'none', '-m', first, second, direct])
            with history.probes(first, old, len(data), root, 'xdelta3') as pair:
                a, b = [path.read_bytes() for path in pair]
                self.assertNotEqual(a[65000], b[65000])
                self.assertEqual(a[:50000], b[:50000])
                history.check_coverage(direct, pair, 'xdelta3')
                for i, path in enumerate([source, *pair]):
                    out = root / str(i)
                    pack.run(['xdelta3', '-d', '-s', path, direct, out])
                    self.assertEqual(out.read_bytes(), target.read_bytes())
                bad = root / 'bad'
                encode(source, source, bad)
                with self.assertRaisesRegex(ValueError, 'unproved'):
                    history.check_coverage(bad, pair, 'xdelta3')
            self.assertTrue(all(not path.exists() for path in pair))

    def test_published_package_rejects_an_extra_or_missing_input(self):
        old = pack.config(pack.HERE / 'release-1.3.5.json')
        cfg = dict(version='1.3.6', sources=old['sources'], targets=old['targets'])
        with self.assertRaises(ValueError):
            history.verification(cfg, {'published-package': Path('not-a-release')})

    @unittest.skipUnless(shutil.which('xdelta3'), 'requires the native xdelta3 command')
    def test_recover_exact_predecessor_patch_from_current_patch_only(self):
        if __package__:
            from . import recovery
        else:
            import recovery
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            usa, old, new = (root / name for name in ('usa', 'old', 'new'))
            usa.write_bytes(hashlib.shake_256(b'base').digest(80000))
            old.write_bytes(usa.read_bytes()[:50000] + hashlib.shake_256(b'new').digest(40000))
            new.write_bytes(old.read_bytes()[:60000] + b'UPDATED' + old.read_bytes()[60007:])
            def encode(source, target):
                path = root / (target.name + '.xdelta')
                pack.run(['xdelta3', '-e', '-A', '-S', 'none', '-D', '-B',
                          str(pack.MULTILINGUAL_SOURCE_WINDOW), '-s', source, target, path])
                return path.read_bytes()
            primary, expected = encode(usa, new), encode(usa, old)
            pin = (len(expected), hashlib.sha256(expected).hexdigest())
            for previous, other in (('1.3.5', '1.3.6'), ('1.3.6', '1.3.5')):
                with self.subTest(previous=previous), mock.patch.dict(recovery.PATCHES[previous], EN=pin):
                    delta = recovery.difference(previous, 'EN', primary, usa, old, root, 'xdelta3')
                    self.assertLess(len(delta), len(expected))
                    self.assertEqual(recovery.recover(previous, 'EN', primary, delta, root, 'xdelta3'), expected)
                    with self.assertRaises(ValueError):
                        recovery.recover(other, 'EN', primary, delta, root, 'xdelta3')
                    for bad, corrupted in ((primary, delta[:-2]), (b'wrong', delta)):
                        with self.assertRaises(ValueError):
                            recovery.recover(previous, 'EN', bad, corrupted, root, 'xdelta3')
                    with self.assertRaises(ValueError):
                        recovery.difference(previous, 'EN', primary, usa, new, root, 'xdelta3')
                    self.assertFalse(any(p.is_dir() for p in root.iterdir()))

    @unittest.skipUnless(shutil.which('xdelta3'), 'requires the native xdelta3 command')
    def test_published_replay_uses_both_projections_and_preserves_accepted_patch(self):
        def pin(path):
            return dict(bytes=path.stat().st_size, sha256=pack.digest(path))

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            full, target, delta = (root / s for s in ('full', 'target', 'patch'))
            full.write_bytes(hashlib.shake_256(b'input').digest(30000))
            target.write_bytes(full.read_bytes()[:12000] + b'new')
            pack.run(['xdelta3', '-e', '-A', '-S', 'none', '-s', full, target, delta])
            source = dict(id='plus-1.01', **pin(full))
            cfg = dict(version='1.3.6', targets=dict(EN=pin(target)), sources=[source],
                       routes_by_target=dict(EN=[source['id']]), locales=dict(EN=dict(folder='EN-English')),
                       rompatcher_commit='a' * 40)
            manifest = dict(version=cfg['version'], language='EN', target=pin(target),
                            rompatcher_commit=cfg['rompatcher_commit'], decoders=['xdelta3', 'RomPatcher.js'],
                            patches=[dict(source=source, file='patch', **pin(delta))])
            prefix = 'Sacred Gold Plus 1.3.6/Optional-Updaters/EN-English/'
            published = root / 'published.zip'
            pack.write_zip(published, {prefix + 'manifest.json': json.dumps(manifest).encode(),
                                       prefix + 'patch': delta.read_bytes()})
            delivery = dict(url='https://example.org/1.3.6/Sacred-Gold-Plus-1.3.6.zip', **pin(published))
            paths = {'published-package': published, 'clean-us': full}
            for locale in pack.MULTILINGUAL_LOCALES:
                paths['target-' + locale] = target
                paths['plus-1.3.5-' + locale.lower()] = full
            with (mock.patch.object(history.download_inputs, 'load_delivery', return_value=delivery),
                  mock.patch.object(pack, 'config', return_value=cfg)):
                self.assertIsNone(history.verification(cfg, paths))
                with self.assertRaises(ValueError):
                    history.verification(cfg, dict(paths, **{'previous-package': published}))
                with self.assertRaises(ValueError):
                    history.verification(cfg, dict(paths, **{'published-package': delta}))
            checked = []

            def verify(patch, probe, digest, expected, work, snapshot, node, xdelta):
                self.assertEqual(digest, pack.digest(probe))
                checked.append(digest)
                result = root / str(len(checked))
                pack.run([xdelta, '-d', '-s', probe, patch, result])
                pack.verify_file(result, expected)

            with (mock.patch.object(history.recovery, 'check_layout'),
                  mock.patch.object(pack, 'verify_delta', side_effect=verify)):
                routes = history.verified_routes(cfg, paths, root, None, 'node', 'xdelta3')
            self.assertEqual(routes, {('plus-1.01', 'EN'): delta.read_bytes()})
            self.assertEqual(len(set(checked)), 2)
