"""Tests that do not require a cartridge image."""
import json
import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from distribution import pack
from sgp12.rom import sha
from . import INDEX, MAN, TARGETS, authenticated, native, build
from . import __main__ as cli


class Challenge(unittest.TestCase):
    def test_base_manifest(self):
        self.assertEqual(sha(INDEX.read_bytes()), MAN)
        self.assertEqual(set(json.loads(INDEX.read_text())['targets']), set(TARGETS))
        self.assertEqual(len(set(TARGETS.values())), 5)
        for language in [*TARGETS, 'unknown']:
            with self.assertRaises(ValueError):
                authenticated(b'', language)

    def test_profile_and_stats(self):
        for name, mode, standard in [('test_profile', 'c', 'c11'), ('test_level', 'c', 'c11'),
                                     ('test_level', 'c++', 'c++17')]:
            with self.subTest(name=name, standard=standard), tempfile.TemporaryDirectory() as d:
                out = Path(d) / 'test'
                src = Path(__file__).with_name(name + '.c')
                subprocess.run(['clang', '-x', mode, '-std=' + standard, '-O2', '-Wall', '-Wextra', '-Werror',
                                str(src), '-o', str(out)], check=True)
                subprocess.run([out], check=True, stdout=subprocess.PIPE)

    def test_domains(self):
        self.assertEqual(native.LIMIT + 100, 0x023CB0CC)
        self.assertEqual(native.END + 4, 0x023DD280)
        self.assertLess(native.BASE, native.END)
        self.assertLess(native.AUX, native.LIMIT)

    def test_select_linked_battle_code(self):
        baseline = (b'primary', {'enter': 1, 'depart': 3, 'grow_stats': 5}, b'second')
        cpp = (bytes(baseline[0]), dict(baseline[1]), bytes(baseline[2]))
        with patch.object(native, '_compile', return_value=baseline) as compile_code:
            self.assertIs(native.build(), baseline)
            self.assertEqual(compile_code.call_count, 1)
            self.assertEqual(compile_code.call_args.args[0].name, 'battle.c')
            self.assertIn('-std=c11', compile_code.call_args.args[1])
        with patch.object(native, '_compile', side_effect=[baseline, cpp]) as compile_code:
            self.assertIs(native.build(cxx17=True), cpp)
            self.assertEqual(compile_code.call_count, 2)
            self.assertEqual(compile_code.call_args.args[0].name, 'battle.cpp')
            self.assertIn('-std=c++17', compile_code.call_args.args[1])
            self.assertNotIn('-std=c11', compile_code.call_args.args[1])
        for bad in [(b'primarx', baseline[1], baseline[2]),
                    (baseline[0], dict(baseline[1], depart=7), baseline[2]),
                    (baseline[0], baseline[1], b'seconf')]:
            with self.subTest(bad=bad), patch.object(native, '_compile', side_effect=[baseline, bad]):
                with self.assertRaisesRegex(ValueError, 'C[+][+]17'):
                    native.build(cxx17=True)

    def test_cxx17_cannot_bypass_authentication(self):
        with patch.object(native, 'build') as link:
            with self.assertRaisesRegex(ValueError, 'unmodified'):
                build(b'', 'IT', 'map', battle_cxx17=True)
            link.assert_not_called()
        with self.assertRaisesRegex(ValueError, 'prebuilt'):
            build(b'', 'IT', 'map', parts=object(), battle_cxx17=True)

    def test_refuse_overwrite_and_save_paths(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            game = root / 'IT.nds'
            game.write_bytes(b'input')
            alias = root / 'alias.nds'
            alias.symlink_to(root / 'missing')
            for dest in [game, root / 'IT.sav', alias]:
                argv = ['challenge', 'IT', str(game), 'map', '--output', str(dest)]
                with self.subTest(dest=dest.name), patch('sys.argv', argv), \
                        contextlib.redirect_stderr(io.StringIO()), patch.object(cli, 'build') as build:
                    with self.assertRaises(SystemExit) as ex:
                        cli.main()
                    self.assertEqual(ex.exception.code, 2)
                    build.assert_not_called()
            self.assertEqual(game.read_bytes(), b'input')
            self.assertFalse((root / 'IT.sav').exists())
            self.assertFalse((root / 'missing').exists())

    def test_invalid_input_never_creates_output(self):
        with tempfile.TemporaryDirectory() as work:
            game = Path(work) / 'IT.nds'
            game.write_bytes(b'wrong version')
            dest = Path(work) / 'test.nds'
            with patch('sys.argv', ['challenge', 'IT', str(game), 'map', '--output', str(dest)]):
                with self.assertRaisesRegex(ValueError, 'unmodified'):
                    cli.main()
            self.assertFalse(dest.exists())


class PatchFrom136(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        self.old = folder / 'old.nds'
        self.old.write_bytes(b'old')
        self.base = folder / 'base.nds'
        self.base.write_bytes(b'base')
        self.output = folder / 'update.xdelta'
        self.args = ['challenge', 'IT', str(self.base), 'map',
                     '--patch-from-136', str(self.old), '--rompatcher', str(folder),
                     '--output', str(self.output)]

    def invoke(self, args):
        with patch('sys.argv', args), contextlib.redirect_stderr(io.StringIO()), \
                contextlib.redirect_stdout(io.StringIO()):
            cli.main()

    def test_patch_requires_new_delta_and_both_inputs(self):
        self.output.write_bytes(b'keep')
        new = str(self.output.with_name('unused.xdelta'))
        with patch.object(cli, 'build') as build:
            for args in [self.args, self.args[:-2], self.args[:-1] + [new + '.sav'],
                         self.args[:-4] + ['--output', new],
                         self.args[:4] + self.args[6:-1] + [new],
                         self.args[:4] + ['--output', new]]:
                with self.assertRaises(SystemExit) as ex:
                    self.invoke(args)
                self.assertEqual(ex.exception.code, 2)
            build.assert_not_called()
        self.assertEqual(self.output.read_bytes(), b'keep')
        self.assertFalse(Path(new).exists())

    def test_patch_mode_is_optional(self):
        game = self.output.with_suffix('.nds')
        with patch.object(cli, 'build', return_value=b'new'), patch.dict(TARGETS, IT=sha(b'new')), \
                patch.object(pack, '_verified_route') as route:
            self.invoke(self.args[:4])
            self.assertFalse(game.exists())
            self.invoke(self.args[:4] + ['--output', str(game)])
            route.assert_not_called()
        self.assertEqual(game.read_bytes(), b'new')

    def test_cpp_option_selects_the_compiler(self):
        with patch.object(cli, 'build', return_value=b'new') as compiled:
            self.invoke(self.args[:4] + ['--battle-cxx17'])
            compiled.assert_called_once_with(b'base', 'IT', Path('map'), battle_cxx17=True)

    def test_sources_match_the_corresponding_update_route(self):
        cfg = pack.config(pack.HERE / 'release-1.3.7.json')
        sources = {row['id']: row for row in cfg['sources']}
        for language in TARGETS:
            old = cli.previous(language)
            route = old['id']
            self.assertIn(route, cfg['routes_by_target'][language])
            self.assertEqual(old['bytes'], cfg['targets'][language]['bytes'])
            for field in ('bytes', 'sha256'):
                self.assertEqual(old[field], sources[route][field])
            self.assertNotEqual(old['sha256'], TARGETS[language])

    def test_wrong_136_rejected_before_build(self):
        with patch.object(cli, 'build') as build, self.assertRaisesRegex(ValueError, 'pin'):
            self.invoke(self.args)
        build.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_original_route_is_shared_by_all_languages(self):
        for language in TARGETS:
            row = cli.original(language)
            self.assertEqual(row['id'], 'clean-us')
            self.assertEqual(row['bytes'], 134217728)
            self.assertEqual(row['sha256'], '65f02a56842b75aa92d775d56d657a56fe3fa993550b04dc20704ab82d760105')

    def test_original_is_distinct_from_update(self):
        args = self.args.copy()
        args[4] = '--patch-from-usa'
        with patch.object(cli, 'build') as build:
            with self.assertRaisesRegex(ValueError, 'pin'):
                self.invoke(args)
            for invalid in [args + self.args[4:6], args[:-4], args[:-2],
                            args[:-1] + [str(self.output.with_suffix('.nds'))]]:
                with self.assertRaises(SystemExit) as ex:
                    self.invoke(invalid)
                self.assertEqual(ex.exception.code, 2)
            build.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_original_decode_and_check_input_again(self):
        self.args[4] = '--patch-from-usa'
        row = dict(id='clean-us', sha256=sha(b'old'), bytes=3)
        with patch.object(cli, 'original', return_value=row) as src, \
                patch.dict(TARGETS, IT=sha(b'new')), patch.object(cli, 'build', return_value=b'new'), \
                patch.object(pack, 'pinned_git_snapshot', return_value=contextlib.nullcontext('snapshot')), \
                patch.object(pack, '_verified_route', return_value=b'delta') as route:
            self.invoke(self.args)
            src.assert_called_once_with('IT', self.old)
            self.assertEqual(route.call_args.args[2]['clean-us'], self.old)
            self.assertEqual(self.output.read_bytes(), b'delta')
            self.old.write_bytes(b'changed')
            other = self.output.with_name('other.xdelta')
            with self.assertRaisesRegex(ValueError, 'pin'):
                self.invoke(self.args[:-1] + [str(other)])
            self.assertFalse(other.exists())

    def test_incomplete_output_is_never_visible(self):
        before = set(self.output.parent.iterdir())
        with self.assertRaisesRegex(ValueError, 'readback'):
            cli.write_new(self.output, b'incomplete', sha(b'complete'))
        self.assertEqual(set(self.output.parent.iterdir()), before)
        self.output.write_bytes(b'other writer')
        with self.assertRaises(FileExistsError):
            cli.write_new(self.output, b'complete', sha(b'complete'))
        self.assertEqual(self.output.read_bytes(), b'other writer')
        self.assertEqual(set(self.output.parent.iterdir()), before | {self.output})

    def test_both_decoders_before_creating_patch(self):
        def verify(source, target, paths, lang, work, decoder, node, xdelta):
            self.assertFalse(self.output.exists())
            self.assertEqual(lang, 'IT')
            self.assertEqual(paths[source['id']], self.old)
            self.assertEqual(paths['target-IT'].read_bytes(), b'new')
            self.assertEqual(target['sha256'], sha(b'new'))
            self.assertEqual(decoder, 'snapshot')
            return b'checked delta'

        old = dict(id='plus-1.3.6-it', sha256=sha(b'old'), bytes=3)
        with patch.object(cli, 'previous', return_value=old), \
                patch.dict(TARGETS, IT=sha(b'new')), patch.object(cli, 'build', return_value=b'new'), \
                patch.object(pack, 'pinned_git_snapshot', return_value=contextlib.nullcontext('snapshot')), \
                patch.object(pack, '_verified_route', side_effect=ValueError('bad decode')) as route:
            with self.assertRaisesRegex(ValueError, 'bad decode'):
                self.invoke(self.args)
            self.assertFalse(self.output.exists())
            self.assertFalse(route.call_args.args[4].exists())
            route.side_effect = verify
            self.invoke(self.args)
            self.assertFalse(route.call_args.args[4].exists())
        self.assertEqual(self.output.read_bytes(), b'checked delta')
        self.assertEqual(self.old.read_bytes(), b'old')
        self.assertEqual(self.base.read_bytes(), b'base')


if __name__ == '__main__':
    unittest.main()
