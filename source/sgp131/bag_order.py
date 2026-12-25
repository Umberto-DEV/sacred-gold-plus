"""Successor to the immutable pockets trial. Use in place of bag_pockets.

Compile once with compile_pockets(scratch), then pass that result to
edits(image, compiled) and verify(installed, compiled). Both check the
payload and entry points before reusing the three native site checks.
"""
from pathlib import Path
import struct
import tempfile

from sgp12.rom import sha
from . import bag_pockets, ui_compile


SOURCE = ui_compile.SOURCE / 'features/capacita-borsa/order.S'
SOURCE_SHA = '3bd1e6f073f4d49ea51fcd9191554a7353e7f44c1ef6b8e27b9ca6be3419ee98'
CODE_SHA = '115721c07969fd0694d229e555fdba12d32093f2a01f2e3e65f9c4740d56168c'
ENTRIES = {'compact': 0x023DCD31, 'sort': 0x023DCDA7}


def _check(compiled):
    code, symbols = compiled
    bag_pockets.require(type(code) is bytes and len(code) <= 256 and sha(code) == CODE_SHA
                        and code[-8:] == struct.pack('<II', bag_pockets.COMPACT | 1,
                                                     bag_pockets.SORT | 1)
                        and bag_pockets.START + 1 == ENTRIES['compact']
                        and all(symbols.get(name) == at for name, at in ENTRIES.items()),
                        'order code or entry points')


def compile_pockets(directory):
    bag_pockets.require(sha(SOURCE.read_bytes()) == SOURCE_SHA, 'order assembly identity')
    with tempfile.TemporaryDirectory(dir=directory) as work:
        tmp = Path(work)
        compiler, _ = ui_compile._toolchain(tmp, successor=True)
        obj = tmp / 'order.o'
        ui_compile._run([compiler, '-cc1as', '-triple', 'thumbv5te-none-eabi',
                         '-target-cpu', 'arm946e-s', '-filetype', 'obj', '-o', str(obj),
                         str(SOURCE)], tmp, {obj.name})
        loader = ui_compile.module(ui_compile.SOURCE / 'features/options/tools/carica_text.py',
                                   'bag_order_loader')
        compiled = loader.load_text(obj.read_bytes(), bag_pockets.START, ENTRIES)
    bag_pockets.require(sha(SOURCE.read_bytes()) == SOURCE_SHA, 'order source changed')
    _check(compiled)
    return compiled


def edits(image, compiled):
    _check(compiled)
    return bag_pockets.edits(image, compiled)


def verify(image, compiled):
    _check(compiled)
    bag_pockets.verify(image, compiled)
