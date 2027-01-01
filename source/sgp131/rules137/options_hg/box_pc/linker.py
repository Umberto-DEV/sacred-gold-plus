"""Verify the Box tables, then link only the enabled authored Thumb units."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import struct
import subprocess
import tempfile

from sgp12.rom import bl_decode, bl_thumb, sha
from sgp13.compiler import compiler_environment, compiler_path
from sgp131.ui_compile import SOURCE

from .layout import BASE, CURSOR, EARLY, LENGTH, MODULES, NATIVE, OVERLAY_SHA, SCROLL, TRAY, require


HERE = Path(__file__).resolve().parent
CLANG_SHA = '47329d4bda4a5d8b231eafd906eb54d319e430157cd435bd89b7809cdbba70af'
FLAGS = ('--target=armv5te-none-eabi', '-mcpu=arm946e-s', '-mthumb', '-Oz',
         '-ffreestanding', '-fno-builtin', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables',
         '-fno-stack-protector', '-std=c11', '-Wall', '-Wextra', '-Werror')
PANEL_SOUND_WAIT = ((0x021EB694, 0x021E7588), (0x021EB6BA, 0x0200604C), (0x021EB6C2, 0x021F0244))
GRID, GRID_ANCHOR = 0x021F90A0, 276
GRID_SHA = '78b9c7b5f7d3c6aaa70ea93441f548b160ca40981e2d9a1fd1dd18a87a293759'
STATE_TABLE, STATE_COUNT = 0x021F7D9C, 179
MOVE_STATE, NEXT_STATE = 0x021EB388, 0x021EB7B0


def read(overlay, address, size):
    offset = address-BASE
    require(0 <= offset <= len(overlay)-size, f'Box overlay span: {address:#x}')
    return overlay[offset:offset+size]


def thumb_entry(value):
    return value & 1 and BASE <= value & ~1 < BASE+LENGTH


def unique_pointer(overlay, address):
    anchor = struct.pack('<I', address)
    at = overlay.find(anchor)
    require(at >= 0 and not at % 4 and overlay.find(anchor, at+1) == -1, 'Box grid pointer is ambiguous')
    return BASE+at


def state_references(overlay):
    table = struct.pack('<I', STATE_TABLE)
    last = STATE_TABLE-BASE
    count, at = 0, overlay.find(table, 0, last)
    while at >= 0:
        for i in range(max(2, at-1024), at-4, 2):
            before, load, index, call = struct.unpack_from('<4H', overlay, i-2)
            if (load & 0xF800 == 0x4800 and ((i+4) & ~3)+(load & 0xFF)*4 == at
                    and before & 0xFFC0 == 0x0080 and index & 0xFE00 == 0x5800
                    and call & 0xFF87 == 0x4780):
                count += 1
        at = overlay.find(table, at+1, last)
    return count


def original_hooks(module):
    return tuple((address, (struct.pack('<I', NATIVE[symbol]) if module in (CURSOR, EARLY, TRAY)
                           else bl_thumb(address, NATIVE[symbol])))
                 for _, _, address, symbol in module.hooks)


def verify_native(overlay):
    """Review all four routes even when only one module will be enabled."""
    require(len(overlay) == LENGTH and sha(overlay) == OVERLAY_SHA, 'Box native overlay identity differs')
    require(sha(read(overlay, GRID+GRID_ANCHOR, 16)) == GRID_SHA, 'Box grid anchor differs')
    layout = unique_pointer(overlay, GRID)-40
    buttons = set()
    for i in range(11):
        entries = struct.unpack('<3I', read(overlay, layout+i*12, 12))
        require(all(not address % 4 and BASE <= address < BASE+LENGTH for address in entries),
                'Box grid descriptor differs')
        callbacks = struct.unpack('<4I', read(overlay, entries[2], 16))
        require(all(thumb_entry(address) for address in callbacks), 'Box grid functions differ')
        buttons.add(callbacks[1])
    require(len(buttons) == 1 and struct.unpack('<I', read(overlay, layout+44, 4))[0]+8 == CURSOR.hooks[0][2],
            'Box cursor route differs')
    require(struct.unpack('<I', read(overlay, layout+56, 4))[0]+8 == TRAY.hooks[0][2],
            'Box tray route differs')

    states = struct.unpack(f'<{STATE_COUNT}I', read(overlay, STATE_TABLE, STATE_COUNT*4))
    require(all(thumb_entry(address) for address in (*states, *NATIVE.values())),
            'Box state or native Thumb entry differs')
    require(states[12] == MOVE_STATE+1 and min((value & ~1) for value in states if (value & ~1) > MOVE_STATE)
            == NEXT_STATE and state_references(overlay) >= 2, 'Box state dispatcher differs')
    for address, target in PANEL_SOUND_WAIT:
        require(read(overlay, address, 4) == bl_thumb(address, target), 'Box panel, sound or wait differs')
    for module in MODULES:
        for address, expected in original_hooks(module):
            require(read(overlay, address, 4) == expected, 'Box native hook differs')
            if module is SCROLL:
                require(MOVE_STATE <= address <= NEXT_STATE-4 and bl_decode(address, expected) is not None,
                        'Box title route differs')


def compile_module(module):
    compiler = compiler_path(CLANG_SHA)
    path = SOURCE/'features/options/tools/carica_text.py'
    spec = spec_from_file_location('box_pc_thumb_text', path)
    loader = module_from_spec(spec)
    spec.loader.exec_module(loader)
    defines = [f'-DBOX_{symbol}_NATIVE={NATIVE[symbol]:#x}' for symbol in sorted(module.symbols)]
    exports_expected = {name: (module.start+relative) | 1 for name, relative, _, _ in module.hooks}
    if module is EARLY:
        source = HERE/'anticipo.c'
        defines = ['-DBOX_EARLY_LINKED=1']
        exports_expected['early_update'] = module.start + 0x7D
    else:
        source = HERE/'ritmo.c'
        defines += ['-DSGP_PC_LINKED=1', f'-DSGP_PC_CURSOR={int(module is CURSOR)}',
                    f'-DSGP_PC_SCROLL={int(module is SCROLL)}', f'-DSGP_PC_TRAY={int(module is TRAY)}']
    with tempfile.TemporaryDirectory(prefix='sgp-box-pc-') as name:
        obj = Path(name)/'part.o'
        args = [compiler, *FLAGS, *defines, '-c', str(source), '-o', str(obj)]
        subprocess.run(args, cwd=name, env=compiler_environment(), check=True,
                       capture_output=True, timeout=5)
        code, exports = loader.load_text(obj.read_bytes(), module.start, tuple(exports_expected))
    require(type(code) is bytes and len(code) == module.size and sha(code) == module.digest
            and all(relative % 2 == 0 and 0 <= relative < module.size for _, relative, _, _ in module.hooks)
            and all(exports.get(name) == address for name, address in exports_expected.items()), 'Box Thumb output or exports differ')
    return code


def patched_hooks(module):
    return tuple((address, (struct.pack('<I', (module.start+relative) | 1) if module in (CURSOR, EARLY, TRAY)
                            else bl_thumb(address, module.start+relative)))
                 for _, relative, address, _ in module.hooks)
