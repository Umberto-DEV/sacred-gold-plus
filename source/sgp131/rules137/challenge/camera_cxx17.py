"""Build the experimental C++17 ARM9 camera and battle patch from USA Rev. 0."""
import argparse
from pathlib import Path
import struct
import tempfile

from distribution import pack
from sgp12.blocchi import camera
from sgp12.rom import Arm9, sha
from sgp131 import ui_compile
from sgp131.ui_compile import require
from . import TARGETS, build
from .__main__ import original, write_new

HERE = Path(__file__).resolve().parent
OLD = '0c756c25d4a08bee9fbe2496c510a45de811bfaba449f3eb0a0e36cdb63ec351'
BODY = '73f8d19b2d1da67e4ded4bb9b55bae7e4bbdea4fd800c7184652848935abaf4a'

# Each experimental image and its direct clean-US xdelta have separate pins.
TRIAL = {
    'DE': ('a81840ffc101e775efea3c2bf7328403de006bd8bbf92e5d80f5924f8aa9807f',
           '8860c4fa87d534ba94f91fc6c209af9c850ea5271bcf510f4d5676de5454725a'),
    'EN': ('09b73f8a5d53d219f068589c8b8b17b28d08f84af9bcc791071424fe9bd920dc',
           '924b164f11c444ae94f0b0f4bd296eea067d0a2baec63a466704944b3400ad9b'),
    'ES': ('af4a932d495c5595eb11dbd2e7772f1c95f4830584bb0b99b061297813841598',
           '3ab91d8ad1a94d8c44a445eaa4476aee835d90757853b74f3fbdabcacfa9d2f8'),
    'FR': ('71f58c41ef021b339366b7197ec9ac989489cc188384204571873c19262e1fbb',
           '066f3883016ea99127de9f354c038ddde6b5a6bbff6b5459b67cecdee569e4a7'),
    'IT': ('c50bc746bea5111aa1fddb1c90afb2d074a034abef64e64d0a048b6528afde3b',
           '59e7ce58135e1c0f70a092ad78607debd45f4400dac6dc39a96f42dc3d3f3780'),
}


def validate(blob):
    require(len(blob) == camera.COD_N == 84, 'unexpected camera size')
    literals = (0x0203B269, camera.STATO, camera.ECC12,
                camera.ECC12 + camera.ECC12_N, camera.MAPHDR)
    require(struct.unpack_from('<5I', blob, 64) == literals, 'camera literals changed')
    require(sha(blob) == BODY, 'unrecognized camera code')


def compile_camera():
    flags = ['-std=c++17' if arg == '-std=c11' else arg for arg in ui_compile.FLAGS]
    flags.extend(['-fno-exceptions', '-fno-rtti', '-fno-threadsafe-statics'])
    with tempfile.TemporaryDirectory() as work:
        root = Path(work).resolve()
        cc, _ = ui_compile._toolchain(root, successor=True)
        obj = root / 'camera.o'
        ui_compile._run([cc, *flags, '-c', str(HERE / 'camera.cpp'), '-o', str(obj)],
                        root, {'camera.o', 'camera.su'})
        loader = ui_compile.module(
            ui_compile.SOURCE / 'features/anim/tools/carica_text.py', 'camera_trial_loader')
        blob, symbols = loader.load_text(obj.read_bytes(), camera.COD, ('camera137',))
        require(symbols['camera137'] == camera.COD + 1, 'camera Thumb entry moved')
        validate(blob)
        return blob


def install(data, language):
    """Replace the existing selector in memory, retaining the original hooks."""
    require(language in TRIAL and sha(data) == TARGETS[language], 'expected exact E2 image')
    arm = Arm9.from_bytes(data)
    old = arm.leggi(camera.COD, camera.COD_N)
    require(sha(old) == OLD, 'unexpected E2 camera selector')
    require(arm.u32(camera.LIT_SITO) == (camera.COD | 1) and
            arm.leggi(camera.SITO, 4) == camera.SITO_BYTE, 'camera hook changed')
    require(arm.leggi(camera.ECC12, camera.ECC12_N) == camera.tabella_codifica(camera.CANONICA),
            'camera exceptions changed')
    body = compile_camera()
    require(body[64:] == old[64:], 'original literals moved')
    arm.scrivi(camera.COD, body)
    result = bytes(arm.raw)
    require(sha(result) == TRIAL[language][0], 'unexpected camera trial image')
    arm.scrivi(camera.COD, old)
    require(arm.raw == data, 'image changed outside the camera selector')
    return result


def make_patch(language, base, charmap, old, checkout, output):
    require(output.suffix == '.xdelta' and not output.exists() and not output.is_symlink(),
            'choose a new .xdelta file')
    require(language in TRIAL, 'unsupported language')
    source = original(language, old)
    candidate = install(build(base.read_bytes(), language, charmap, battle_cxx17=True), language)
    image_hash, patch_hash = TRIAL[language]
    target = dict(bytes=len(candidate), sha256=image_hash)
    cfg = pack.config(pack.HERE / 'release-1.3.7.json')
    with tempfile.TemporaryDirectory() as name, pack.pinned_git_snapshot(
            checkout, cfg['rompatcher_commit']) as decoder:
        work = Path(name)
        game = work / 'trial.nds'
        game.write_bytes(candidate)
        pack.verify_file(game, target)
        paths = {source['id']: old, 'target-' + language: game}
        delta = pack._verified_route(source, target, paths, language, work, decoder, 'node', 'xdelta3')
    pack.verify_file(old, source)
    write_new(output, delta, patch_hash)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('language', choices=sorted(TRIAL))
    parser.add_argument('base', type=Path, help='1.3.7 development base in the selected language')
    parser.add_argument('charmap', type=Path)
    parser.add_argument('--patch-from-usa', required=True, type=Path)
    parser.add_argument('--rompatcher', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    make_patch(args.language, args.base, args.charmap, args.patch_from_usa,
               args.rompatcher, args.output)
    print(TRIAL[args.language][1], args.output)


if __name__ == '__main__':
    main()
