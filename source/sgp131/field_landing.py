"""Align the 2D move portraits with the field camera that is actually active."""
from sgp12.blz import blz_comprimi_ottimo, blz_decomprimi, ndspy_decomprimi_sicuro
from sgp12.rom import sha, bl_thumb
from . import overworld
from .field_transition import TRANSFER, replace, require

START, END = 0x023D5D00, 0x023D5E00
BASE, LENGTH, PACKED = 0x02245B80, 58016, 42700
CODE = '735c46eb6827fdb1e768142f594cf50499824df849021f8002f24ee730233268'
BEFORE = 'c6bd588b571578410cd7a0acef088abd1613b974d6c604acaf16f2fb63bc4093'
AFTER = '18634317d0eeea81aa2247749eff61a0387ce160ff3c1d63b2200188e98287e3'


def assemble(work):
    code, symbols = overworld.assemble(work, 'overworld/landing.S', START, ('land', 'cutin'))
    require(sha(code) == CODE and len(code) == TRANSFER-START == 100 and
            symbols['land'] == START+0x21 and symbols['cutin'] == START+0x37, 'landing code')
    return code, symbols


def change_scene(raw, symbols):
    require(len(raw) == LENGTH and sha(raw) == BEFORE, 'move overlay preimage')
    data = bytearray(raw)
    for site, key, target in ((0x0224B3D8, 'land', 0x020247D4),
                              (0x0224961C, 'cutin', 0x0224A418),
                              (0x02249A20, 'cutin', 0x0224A418)):
        replace(data, BASE, site, bl_thumb(site, target), bl_thumb(site, symbols[key]))
    require(sha(data) == AFTER, 'landing hook targets')
    return bytes(data)


def edits(image, parts):
    code, symbols = parts
    require(image.records[2][:3] == (2, BASE, LENGTH) and
            image.records[2][6:] == (2, 0x01000000 | PACKED) and len(image.file(2)) == PACKED,
            'move overlay directory')
    require(sha(code) == CODE and image.arm(START, END-START) == bytes(END-START),
            'landing slot')
    require(image.arm(0x0202313C, 12) == bytes.fromhex('014908607047c04604221d02'),
            'active camera pointer')
    data = change_scene(image.overlay(2), symbols)
    packed = blz_comprimi_ottimo(data, bersaglio=PACKED)
    require(len(packed) == PACKED and
            blz_decomprimi(packed, LENGTH) == ndspy_decomprimi_sicuro(packed, LENGTH) == data,
            'move overlay roundtrip')
    return [('field-moves', image.files[2][0], packed), ('landing', image.offset(START, len(code)), code)]
