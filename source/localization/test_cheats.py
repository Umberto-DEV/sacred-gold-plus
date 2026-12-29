"""Latest-only project cheat catalogues: identity, static gates and localization."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from cheats.gender import gender_code, nature_code
from distribution import release_series

try:
    from localization import cheats
except ImportError:
    cheats = None


class ProjectCheatTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(cheats, 'current localized project cheat generator missing')

    def test_133_identity_is_admitted_before_parser_and_unknown_versions_are_rejected(self):
        raw = bytes(512)
        import hashlib
        cfg = dict(version='1.3.3', targets={'EN': dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())})
        class ParserReached(Exception): pass
        with tempfile.TemporaryDirectory() as work, patch.object(cheats, 'NintendoDSRom', side_effect=ParserReached) as parser:
            with self.assertRaises(ParserReached):
                cheats.generate('EN', raw, Path(work)/'out', contract=cfg)
            parser.assert_called_once_with(raw)
            parser.reset_mock()
            cfg['version'] = '1.3.5'
            with self.assertRaisesRegex(ValueError, 'identity'):
                cheats.generate('EN', raw, Path(work)/'unknown', contract=cfg)
            parser.assert_not_called()
            self.assertEqual(list(Path(work).iterdir()), [])

    def test_all_five_catalogues_have_every_required_localized_field(self):
        for locale in ('EN', 'IT', 'FR', 'ES', 'DE'):
            words = cheats.load_words(locale)
            self.assertEqual(set(words), cheats.REQUIRED)
            for name in cheats.CODES:
                self.assertTrue(words[name + '.name'].strip())
                self.assertTrue(words[name + '.note'].strip())

    def test_preimage_checks_bind_region_and_complete_context(self):
        specification = [('ARM9:0', 0x02000002, 2, hashlib.sha256(b'AB').hexdigest())]
        self.assertTrue(cheats.check_context(specification, [('ARM9:0', 0x02000000, b'xxABxx')]))
        self.assertFalse(cheats.check_context(specification, [('overlay:2', 0x02000000, b'xxABxx')]))
        self.assertFalse(cheats.check_context(specification, [('ARM9:0', 0x02000000, b'xxACxx')]))

    def test_money_is_omitted_and_mismatched_code_is_not_relabelled_verified(self):
        accepted, omitted = cheats.select_codes([])
        self.assertFalse(accepted)
        self.assertEqual(omitted['money'], 'runtime')
        self.assertEqual(omitted['fast_text'], 'preimage')

    def test_static_hash_match_does_not_bypass_the_original_equality_guard(self):
        address = 0x0200FA78
        native = b'\x0c\x9a' + bytes(36)
        def admit(raw):
            contexts = {'transitions': [('ARM9:0', address, len(raw), hashlib.sha256(raw).hexdigest())]}
            with patch.dict(cheats.CONTEXTS, contexts, clear=True):
                return cheats.select_codes([('ARM9:0', address, raw)])
        accepted, omitted = admit(native)
        self.assertEqual(accepted, ['transitions'])
        self.assertEqual(omitted, {'money': 'runtime'})
        accepted, omitted = admit(b'\x0c\x9b' + native[2:])
        self.assertEqual(accepted, [])
        self.assertEqual(omitted['transitions'], 'preimage')

    def test_seven_project_streams_retain_original_words_and_order(self):
        # Digest of the seven independently supplied project MCH streams,
        # normalized to ASCII spaces, one stream per line, no final newline.
        digest = hashlib.sha256('\n'.join(cheats.CODES.values()).encode('ascii')).hexdigest()
        self.assertEqual(digest, '6e0175b5206089772ee2f0c7196d812fdd465e68c81c229e8b56e17b611c6766')

    def test_mch_respects_native_parser_line_and_description_limits(self):
        # melonDS ARCodeFile::Load reads 1024-byte lines and 255-byte DESC
        # fields. Long translated prose must stay in comments/README.
        with tempfile.TemporaryDirectory() as work:
            for locale in ('EN', 'IT', 'FR', 'ES', 'DE'):
                identity = dict(version='1.3.2', locale=locale, gameid='IPKE 12345678', sha256='a' * 64)
                paths = cheats.emit(locale, identity, list(cheats.CONTEXTS), {'money': 'runtime'}, Path(work)/locale)
                lines = next(p for p in paths if p.suffix == '.mch').read_bytes().splitlines()
                for line in lines:
                    self.assertLessEqual(len(line), 1022, (locale, line))
                    if line.startswith(b'DESC '):
                        self.assertLessEqual(len(line[5:]), 255, (locale, line))

    def test_wrong_whole_rom_hash_fails_before_output_creation(self):
        cfg = {'version': '1.3.2', 'targets': {'EN': {'sha256': '0' * 64, 'bytes': 512}}}
        with tempfile.TemporaryDirectory() as work:
            output = Path(work) / 'new'
            with self.assertRaisesRegex(ValueError, 'identity'):
                cheats.generate('EN', bytes(512), output, contract=cfg)
            self.assertFalse(output.exists())

    def test_three_formats_are_localized_current_and_initially_off(self):
        identity = dict(version='1.3.2', locale='ES', gameid='IPKE 12345678', sha256='a' * 64)
        with tempfile.TemporaryDirectory() as work:
            output = Path(work) / 'new'
            paths = cheats.emit('ES', identity, ['transitions'], {'money': 'runtime'}, output)
            self.assertEqual({p.suffix for p in paths}, {'.xml', '.mch', '.txt'})
            xml = ET.parse(next(p for p in paths if p.suffix == '.xml')).getroot()
            self.assertEqual(xml.findtext('game/gameid'), 'IPKE 12345678')
            self.assertEqual(xml.findtext('game/folder/cheat/name'), 'Transiciones rápidas')
            self.assertEqual(xml.findtext('game/folder/cheat/codes'),
                             '9200FA78 00009A0C 1200FA78 00002200 1200FA9C 00002200 D2000000 00000000')
            mch = next(p for p in paths if p.suffix == '.mch').read_text()
            self.assertIn('CODE 0 Transiciones rápidas', mch)
            self.assertIn('IPKE 12345678', mch)
            self.assertIn('a' * 64, next(p for p in paths if p.suffix == '.xml').read_text())
            readme = next(p for p in paths if p.suffix == '.txt').read_text()
            self.assertIn('a' * 64, readme)
            self.assertNotIn('1.2.3', readme)
            before = {p: p.read_bytes() for p in paths}
            with self.assertRaises(FileExistsError):
                cheats.emit('ES', identity, ['transitions'], {}, output)
            self.assertEqual(before, {p: p.read_bytes() for p in paths})

    def test_final_identity_uses_header_bytes_not_locale_filename(self):
        header = bytearray(512); header[12:16] = b'IPKE'
        self.assertEqual(cheats.game_id(bytes(header)), 'IPKE 22AC71AE')


class WildCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.contract = json.loads(Path(release_series.__file__).with_name('release-1.3.6.json').read_text())
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.out = Path(self.temporary.name) / 'new'
        self.codes = {k: v for k, v in cheats.CODES.items() if k != 'money'}
        self.codes.update({f'nature_{n:02d}': nature_code(n) for n in range(25)})

    def test_preview_only_accepts_real_136_and_cannot_enable_another_release(self):
        raw = b'\0' * 12 + b'IPKE' + bytes(496)
        fake = dict(self.contract, targets={'EN': dict(bytes=512, sha256=hashlib.sha256(raw).hexdigest())})
        with patch.object(cheats, 'NintendoDSRom') as parser:
            for fn, contract in [(cheats.preview, self.contract), (cheats.preview, fake),
                                 (cheats.preview, dict(fake, version='1.3.7')),
                                 (cheats.generate, dict(fake, version='1.3.7'))]:
                with self.assertRaisesRegex(ValueError, 'identity'):
                    fn('EN', raw, self.out, contract=contract)
            parser.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_header_revision_is_checked_before_parsing_only_from_136(self):
        raw = bytearray(512)
        raw[12:16] = b'IPKE'
        raw[30] = 1
        raw = bytes(raw)
        target = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
        contract = dict(self.contract, targets={'EN': target})
        with patch.object(cheats, 'NintendoDSRom', side_effect=AssertionError('parser reached')) as parser:
            for fn in (cheats.preview, cheats.generate):
                with self.assertRaisesRegex(ValueError, 'revision'):
                    fn('EN', raw, self.out, contract=contract)
            parser.assert_not_called()
            with self.assertRaisesRegex(AssertionError, 'parser reached'):
                cheats.generate('EN', raw, self.out, contract=dict(contract, version='1.3.5'))
        self.assertFalse(self.out.exists())

    def test_generate_137_isolated_recipe_and_wrong_target(self):
        # A stub header and temporary registry exercise dispatch, not ROM compatibility.
        version = '1.3.7'
        raw = bytes(12) + b'IPKE' + bytes(496)
        target = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
        contract = dict(version=version, package_revision='r1', targets={'EN': target})
        directory = Path(self.temporary.name)
        manifest = directory / 'game-1.3.7.json'
        manifest.write_text(json.dumps(contract))
        with (patch.object(cheats, 'VERSIONS', (version,)),
              patch.object(cheats, 'STAGED', (version,)),
              patch.object(release_series, 'R1', (version,)),
              patch.object(release_series, '__file__', str(directory / 'release_series.py')),
              patch.object(cheats, 'NintendoDSRom') as parser,
              patch.object(cheats, 'ndspy_load_arm9_sicuro') as arm9,
              patch.object(cheats, 'ndspy_load_overlays_sicuri', return_value={}),
              patch.object(cheats, '_select_catalogue', return_value=self.codes) as selection):
            arm9.return_value.sections = []
            rejected = directory / 'rejected'
            changed = raw + b'X'
            other = dict(bytes=len(changed), sha256=hashlib.sha256(changed).hexdigest())
            self.assertEqual(cheats.game_id(changed), cheats.game_id(raw))
            with self.assertRaisesRegex(ValueError, 'identity'):
                cheats.generate('EN', changed, rejected, contract=dict(contract, targets={'EN': other}))
            parser.assert_not_called()
            self.assertFalse(rejected.exists())
            paths = cheats.generate('EN', raw, self.out, contract=contract)
            parser.assert_called_once_with(raw)
            selection.assert_called_once_with([])
        self.assertEqual([p.name for p in paths],
                         ['Sacred-Gold-Plus-EN.xml', 'Sacred-Gold-Plus-EN.mch', 'README.txt'])
        for path in paths:
            self.assertEqual(path.parent, self.out)
            self.assertIn('Sacred Gold Plus 1.3.7', path.read_text())
        folders = ET.parse(paths[0]).findall('game/folder')
        self.assertEqual([len(f.findall('cheat')) for f in folders], [6, 25])

    def test_nature_order_matches_independent_native_bank_34(self):
        # SHA-256 of the 25 native names in index order, LF-separated, no trailing LF.
        expected = {
            'EN': '5d90399f2a935b6f340250d7185e10a4a1603e54c9a2991dc71044361ea312cc',
            'IT': 'e0954582401293bb515ac0539f15a165220ab87f43ea5e0d93d70a3a9c5b5ad1',
            'ES': 'e1cb234463f464ff34d9338f759ca36f3c3abcda0740db9ebbb6071b15c2301d',
            'FR': '99daa6b17f3d0a40a06ce09703246534c371969266d105743180bbd4e9fc1a33',
            'DE': '520a0e0236969a85904c93b6fcb3f52ca5e81757ff06f0f0cb9e448140574583',
        }
        for locale, digest in expected.items():
            with self.subTest(locale=locale):
                words = cheats.load_words(locale, wild=True)
                names = '\n'.join(words[key] for key in cheats.NATURES)
                self.assertEqual(hashlib.sha256(names.encode('utf-8')).hexdigest(), digest)

    def test_all_75_historical_pins_from_corrected_132_through_136(self):
        # The corrected 1.3.2 and four successors share the same five header IDs.
        # This checks the serializer without needing a copy of any game.
        for revision in ('1.3.2-r4', '1.3.3', '1.3.4', '1.3.5', '1.3.6'):
            path = Path(release_series.__file__).with_name(f'release-{revision}.json')
            contract = json.loads(path.read_text())
            for locale in cheats.LOCALES:
                with self.subTest(revision=revision, locale=locale):
                    pins = contract['locales'][locale]['cheats']
                    identity = self.identity(locale, contract)
                    paths = cheats.emit(locale, identity, list(cheats.CONTEXTS),
                                        {'money': 'runtime'}, self.out / revision / locale)
                    self.assertEqual(pins, [dict(name=p.name, bytes=p.stat().st_size,
                                                 sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                                            for p in paths])

    def identity(self, locale, contract=None):
        contract = self.contract if contract is None else contract
        ids = {'DE': 'IPKE 1AE54855', 'EN': 'IPKE 225702E0', 'ES': 'IPKE 58C6DC8E',
               'FR': 'IPKE FA0A7D37', 'IT': 'IPKE DF9E2602'}
        return dict(version=contract['version'], locale=locale, gameid=ids[locale],
                    sha256=contract['targets'][locale]['sha256'])

    def test_whole_nature_window_both_guards_and_overlay_ambiguity(self):
        address = 0x0206E108
        raw = bytearray(0x114)
        raw[:4] = bytes.fromhex('f8b586b0')
        raw[0x44:0x48] = bytes.fromhex('f0b589b0')
        main = ('ARM9:0', address, raw)

        def spec():
            return [('ARM9:0', address, len(raw), hashlib.sha256(raw).hexdigest())]

        with patch.object(cheats, 'select_codes', return_value=(list(cheats.CONTEXTS), {'money': 'runtime'})):
            with patch.object(cheats, 'NATURE_CONTEXT', spec()):
                self.assertEqual(cheats._select_catalogue([main]), self.codes)
                with self.assertRaises(ValueError):
                    cheats._select_catalogue([main, ('overlay:1', address, raw)])
                raw[-1] ^= 1
                with self.assertRaises(ValueError):
                    cheats._select_catalogue([main])
            for offset in (0, 0x44):
                raw[offset] ^= 1
                with patch.object(cheats, 'NATURE_CONTEXT', spec()), self.assertRaises(ValueError):
                    cheats._select_catalogue([main])
                raw[offset] ^= 1

    def test_no_partial_output_or_unapproved_streams(self):
        identity = self.identity('EN')
        with self.assertRaises(ValueError):
            cheats._emit_catalogue('EN', identity, [], self.out)
        for replacement in [nature_code(1), gender_code('male', 0), cheats.CODES['money']]:
            with patch.object(cheats, '_select_catalogue', return_value=dict(self.codes, nature_00=replacement)):
                with self.assertRaises(ValueError):
                    cheats._emit_catalogue('EN', identity, [], self.out)
        self.assertFalse(self.out.exists())

    def test_overlay_guard_must_select_exactly_one_region(self):
        raw = bytes.fromhex('01402020')
        overlay = ('overlay:1', 0x021FBC38, raw)
        self.assertIn('outlines', cheats.select_codes([overlay])[0])
        for extra in [overlay, ('overlay:7', 0x021FBC38, raw)]:
            self.assertNotIn('outlines', cheats.select_codes([overlay, extra])[0])

    def test_bad_text_is_rejected_before_output(self):
        path = Path(cheats.__file__).parent / 'locales/EN/cheats.json'
        data = json.loads(path.read_text())
        wild = data['wild']
        for field, value in [('nature_00', wild['nature_01']), ('nature_00', 'é' * 64),
                             ('nature_00', 'Hardy\nCODE 1 other'), ('nature.note', 'é' * 128),
                             ('folder', ''), ('nature.folder', 'é' * 64), ('nature_00', '1.3.7'),
                             ('camera.note', '0x023DFFFC'), ('nature_00', 'Hardy\x00')]:
            invalid = dict(data, wild=dict(wild, **{field: value}))
            with patch.object(Path, 'read_text', return_value=json.dumps(invalid)), self.assertRaises(ValueError):
                cheats.load_words('EN', wild=True)
        for invalid in [dict(data, language='ES'), dict(data, wild=dict(wild, extra='Hardy'))]:
            with patch.object(Path, 'read_text', return_value=json.dumps(invalid)), self.assertRaises(ValueError):
                cheats.load_words('EN', wild=True)

    def test_five_locales_two_folders_exact_streams_all_off_and_one_nature(self):
        for locale in cheats.LOCALES:
            identity = dict(self.identity(locale), revision=0)
            with patch.object(cheats, '_select_catalogue', return_value=self.codes):
                xml, mch, readme = cheats._emit_catalogue(locale, identity, [], self.out / locale)
                with self.assertRaises(FileExistsError):
                    cheats._emit_catalogue(locale, identity, [], self.out / locale)
            stem = f'Sacred-Gold-Plus-{locale}'
            self.assertEqual([xml.name, mch.name, readme.name], [stem + '.xml', stem + '.mch', 'README.txt'])
            for path in [xml, mch, readme]:
                self.assertIn('ROM Rev. 0', path.read_text())
                for field in identity.values():
                    self.assertIn(str(field), path.read_text())
            words = cheats.load_words(locale, wild=True)
            self.assertIn('Android', words['conflicts'])
            for key in ('conflicts', 'money_omitted', 'static_limits'):
                self.assertIn(words[key], readme.read_text())
                self.assertNotIn(words[key], xml.read_text())
                self.assertNotIn(words[key], mch.read_text())
            root = ET.parse(xml).getroot()
            self.assertEqual(root.findtext('game/gameid'), identity['gameid'])
            folders = root.findall('game/folder')
            self.assertEqual([len(f.findall('cheat')) for f in folders], [6, 25])
            records = root.findall('game/folder/cheat')
            self.assertEqual([r.findtext('codes') for r in records], list(self.codes.values()))
            lines = mch.read_text().splitlines()
            self.assertTrue(all(len(line.encode()) <= 1022 for line in lines))
            self.assertEqual([l for l in lines if l.startswith('CAT ')],
                             [f'CAT {i} ' + f.findtext('name') for i, f in enumerate(folders)])
            self.assertEqual([l for l in lines if l.startswith('CODE ')],
                             ['CODE 0 ' + r.findtext('name') for r in records])
            self.assertEqual([l for l in lines if l.startswith('DESC ')],
                             ['DESC ' + r.findtext('note') for r in records])
            self.assertEqual(' '.join(l for l in lines if l and not l.startswith(('#', 'CAT ', 'CODE ', 'DESC '))),
                             ' '.join(self.codes.values()))
            self.assertEqual(len({r.findtext('name') for r in records}), 31)
            for item in root.iter():
                if item.tag in ('name', 'note'):
                    self.assertNotIn('ROM Rev.', item.text)
                    self.assertNotRegex(item.text, r'0x[0-9A-Fa-f]+|\d+\.\d+\.\d+|SHA-256|ARM9|overlay')
            self.assertIn('PID', readme.read_text())


if __name__ == '__main__':
    unittest.main()
