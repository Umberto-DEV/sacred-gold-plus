"""Experimental tail call for the existing ANIM2 v5d attribute bridge.

setattr5 is a void Thumb function with three register arguments. Each caller
already supplies the Thumb return address via BL. The PC-relative load at
+0 and the old one at +2 both use Align(PC, 4) + 4, the literal at +8.
BX forwards the same arguments and lets Pokepic_SetAttr return directly.
The old BLX/POP pair at +4 becomes unreachable. The stop trampoline that
classifies callers by LR is a different function and remains untouched.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import struct

from sgp12.manutenzione import CORE_SHA
from sgp12.rom import bl_decode
from .battle_animation_spit_up import (POKEPIC_SET_ATTR, POKEPIC_SET_ATTR_END,
                                       POKEPIC_SET_ATTR_SHA256)


BASE = 0x023DB500
BRIDGE = BASE + 0x5F0
ORIGINAL = bytes.fromhex('80b5 014b 9847 80bd a5870002')
TAIL = bytes.fromhex('014b 1847')  # ldr r3,[pc,#4] / bx r3
BUILD = Path(__file__).resolve().parents[1] / 'sgp12/build'


def _need(condition, reason):
    if not condition:
        raise ValueError('ANIM2: ' + reason)


@lru_cache(maxsize=1)
def _data():
    """Reconstruct the idle tables, cold state and copy barrier from their owners."""
    data = bytearray(0x200)
    for offset, file in ((0, 'anim2/canarino'), (0x20, 'anim2/tab_u'),
                         (0x40, 'anim2/par'), (0x60, 'anim2/siti'),
                         (0x160, 'manutenzione/copie')):
        raw = (BUILD / (file + '.bin')).read_bytes()
        data[offset:offset + len(raw)] = raw
    data[0xA1] = 0x5A
    return bytes(data)


def _check_native(native):
    # The pinned switch reads a signed halfword at +0x12 + 2*attr and
    # adds it to the Thumb PC at +0x14. Validate the complete selected path
    # for any input value, including restoration during a move or teardown.
    # No stack, extra calls, or LR use except the final BX LR are allowed.
    _need(sha256(native).hexdigest() == POKEPIC_SET_ATTR_SHA256, 'native setter identity')
    for attr, offset in ((4, 0x2E), (12, 0x34), (13, 0x36), (22, 0x76), (38, 0x5B)):
        entry = 0x14 + struct.unpack_from('<h', native, 0x12 + 2*attr)[0]
        if offset <= 62:
            # STRH r2,[r0,#offset]
            store = (0x8002 | ((offset // 2) << 6),)
        else:
            # ADDS r0,#offset then STRB (pose) or STRH (shadow) r2,[r0]
            store = (0x3000 | offset, 0x7002 if attr == 38 else 0x8002)
        expected = struct.pack('<' + 'H' * (1 + len(store)), *store, 0x4770)
        _need(entry >= 0x70 and entry % 2 == 0 and native[entry:entry+len(expected)] == expected,
              f'attribute {attr} store or return')


def _check(image, head):
    block = image.arm(BASE, 0x800)
    _need(block[0x5F0:0x5FC] == head + ORIGINAL[4:], 'attribute bridge')
    _need(sha256(block[:0x5F0] + ORIGINAL).hexdigest() == CORE_SHA, 'v5d code')
    _need(block[0x5FC:] == bytes(4) + _data(), 'cold data or copy barrier')
    overlay = image.overlay(12)
    base = 0x022378C0
    idle, stop = 0x0226200C - base, 0x02262014 - base
    _need(overlay[idle:idle+4] == struct.pack('<I', 0x023DBC9B),
          'idle copy barrier entry')
    _need(overlay[stop:stop+2] == b'\x10\xb5', 'stop must save the original LR')
    for site, target in ((0x0223EBD8, 0x023DB65C), (0x0225DC8A, 0x023DB5B8),
                         (0x02262016, 0x023DB70C), (0x02262036, POKEPIC_SET_ATTR)):
        at = site - base
        raw = overlay[at:at+4]
        _need(len(raw) == 4 and bl_decode(site, raw) == target, f'overlay 12 call at {site:#x}')
    native = bytes(image.arm(POKEPIC_SET_ATTR, POKEPIC_SET_ATTR_END - POKEPIC_SET_ATTR))
    _check_native(native)


def edits(image):
    _check(image, ORIGINAL[:4])
    return [('battle-motion-tail', image.offset(BRIDGE, len(TAIL)), TAIL)]


def verify(image):
    _check(image, TAIL)
