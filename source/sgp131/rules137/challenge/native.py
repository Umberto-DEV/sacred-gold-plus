"""Link two small Thumb modules in disjoint, previously reserved ARM9 ranges."""
from pathlib import Path
import tempfile

from sgp131 import ui_compile

HERE = Path(__file__).resolve().parent
# Four bytes at END hold the current BattleSystem pointer. The second
# range ends before the 100-byte table of per-slot HP anchors.
BASE, END = 0x023DCE40, 0x023DD27C
AUX, LIMIT = 0x023CAE00, 0x023CB068


def build(*, cxx17=False):
    """Keep the original C build as the reference for the two Thumb modules."""
    reference = _compile(HERE / 'battle.c', ui_compile.FLAGS)
    if not cxx17:
        return reference
    flags = ['-std=c++17' if arg == '-std=c11' else arg for arg in ui_compile.FLAGS]
    flags.extend(['-fno-exceptions', '-fno-rtti', '-fno-threadsafe-statics'])
    result = _compile(HERE / 'battle.cpp', flags)
    ui_compile.require(result == reference, 'C++17 battle code or entry addresses differ from C11')
    return result


def _compile(source, flags):
    with tempfile.TemporaryDirectory() as work:
        root = Path(work).resolve()
        cc, _ = ui_compile._toolchain(root, successor=True)
        loader = ui_compile.module(
            ui_compile.SOURCE / 'features/options/tools/carica_text.py', 'battle_loader')
        sources = root / 'primary.o', root / 'second.o'
        allowed = set()

        def link(obj, base, entries, defines=()):
            allowed.update((obj.name, obj.with_suffix('.su').name))
            ui_compile._run([cc, *flags, *defines, '-c', str(source),
                             '-o', str(obj)], root, allowed)
            data, symbols = loader.load_text(obj.read_bytes(), base, entries)
            for name in entries:
                addr = symbols[name]
                ui_compile.require(addr & 1 and base < addr < base + len(data),
                                   'Thumb entry ' + name)
            return data, symbols

        primary, main = link(sources[0], BASE, ['enter', 'get', 'put', 'restore'])
        imports = ['-DAUX', '-DGET_ADDR=' + hex(main['get']),
                   '-DPUT_ADDR=' + hex(main['put']), '-DREST_ADDR=' + hex(main['restore'])]
        extra, sub = link(sources[1], AUX, ['depart', 'grow_stats'], imports)
        ui_compile.require(BASE + len(primary) <= END and AUX + len(extra) <= LIMIT,
                           'battle module exceeds reservation')
        return primary, dict(enter=main['enter'], depart=sub['depart'],
                             grow_stats=sub['grow_stats']), extra
