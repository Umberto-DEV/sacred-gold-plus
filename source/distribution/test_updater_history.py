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
