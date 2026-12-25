"""Bounded cartridge readers for the normal build and isolated comparisons."""
import struct

from sgp12.rom import bl_thumb, sha
from . import overworld, ui_compile

BRIDGE = 0x023CB800
CAPACITY = 12272
START, TABLE, PAIRS, FONTS, CACHE = 0x023CDE40, 0x023CE100, 0x023CE248, 0x023CE39C, 0x023CE3A4
CACHE_BYTES = 16 * (4 + 64)
SOURCE = 'overworld/menu_reads.S'
SOURCE_SHA = '71e0484fd1bc7c311b2d7c53eddc932c3f840149784dc4f45be19aa010ebd00e'
BRIDGE_SHA = '87bee77b03d81739c01b61fc8f86671849b9a1813f2777337888f9f2221d9a51'
COMPACT_BRIDGE_SHA = 'ceb05246fdd7813ded926d4c1190c0beb04e8b69b45aa4725dcc294c9a88201b'
BRIDGE_EXPORTS = {
    'ui_bridge_settings_init': 0x023CD015, 'ui_bridge_guide_init': 0x023CD32D,
    'ui_bridge_main': 0x023CD339, 'ui_bridge_exit': 0x023CD921,
}
READERS = (
    (0x0200732C, 0x55C, 'aeca11bcb1a4594d3bc41d6d2cf296f12f0f4f262a4e113c6910d0a398904875'),
    (0x02026110, 0x024, 'c0ea150599a32a2629e83968f8a89783f476a15da1ae574d93be953d6f2330c0'),
)
SITES = (
    ('archives', 0x0200735E, 'afa30822', 'lookup'),
    ('archives', 0x020076AC, '201c0c21', 'opened'),
    ('archives', 0x02007748, 'fff7aafe', 'pair'),
    ('archives', 0x020077B8, 'fff772fe', 'pair'),
    ('archives', 0x02007812, 'fff745fe', 'pair'),
    ('glyphs',   0x0202612C, 'e1f7a6fb', 'glyph'),
)
MODES = frozenset(row[0] for row in SITES)
ARCHIVES = (8, 12, 14, 15, 16, 17, 18, 20, 21, 27, 32, 37, 38, 39, 41, 63, 65, 68,
            81, 103, 108, 148, 163)


def require(ok, message):
    if not ok:
        raise ValueError('menu readers: ' + message)


def directory(raw):
    """Check all spans, including the last one and localized BTNF padding."""
    require(len(raw) >= 52 and raw[:20] == struct.pack(
        '<4sHHIHH4s', b'NARC', 0xfffe, 0x100, len(raw), 16, 3, b'BTAF'), 'NARC header')
    fat, count, reserved = struct.unpack_from('<IHH', raw, 20)
    btnf = 16 + fat
    require(count and not reserved and fat == 12 + count*8 and btnf+8 <= len(raw),
            'BTAF length')
    tag, size = struct.unpack_from('<4sI', raw, btnf)
    gmif = btnf + size
    require(tag == b'BTNF' and size in (16, 20) and gmif <= 65535 and gmif+8 <= len(raw)
            and raw[gmif:gmif+8] == struct.pack('<4sI', b'GMIF', len(raw)-gmif),
            'BTNF or GMIF length')
    pairs = list(struct.iter_unpack('<II', raw[28:btnf]))
    previous = 0
    for start, end in pairs:
        require(previous <= start <= end <= len(raw)-gmif-8, 'member order or bounds')
        previous = end
    return gmif, pairs


def boundaries(pairs):
    """Adjacent members share their boundary. No rounding across padding."""
    offsets = [0]
    for start, end in pairs:
        require(start == offsets[-1]*4 and start <= end < 0x40000 and end % 4 == 0,
                'model offsets')
        offsets.append(end//4)
    return struct.pack(f'<{len(offsets)}H', *offsets)


def _metadata(image):
    gmifs = [0]*164
    models = None
    for number in ARCHIVES:
        path = ('a/' + '/'.join(f'{number:03d}') + '\0').encode('ascii')
        pointer = 0x0210F1F0 - number*8
        require(image.arm(0x0210F210 + number*4, 4) == struct.pack('<I', pointer)
                and image.arm(pointer, 8) == path, 'archive path')
        gmifs[number], pairs = directory(image.file(129 + number))
        if number == 103:
            require(len(pairs) == 169 and gmifs[number] == 1396, 'model archive')
            models = boundaries(pairs)
        elif number == 108:
            require(pairs == [(24*i, 24*i+24) for i in range(222)], 'fixed archive')
    start, end = image.files[145]
    require(end-start >= 64 and models is not None, 'font or model span')
    data = struct.pack('<164H', *gmifs)
    require(TABLE+len(data) == PAIRS and PAIRS+len(models) == FONTS and FONTS+8 == CACHE,
            'table layout')
    return data + models + struct.pack('<II', start, end)


def compile_readers(directory):
    source = ui_compile.SOURCE / 'features' / SOURCE
    names = ('lookup', 'opened', 'pair', 'glyph')
    require(sha(source.read_bytes()) == SOURCE_SHA, 'assembly identity')
    code, symbols = overworld.assemble(directory, SOURCE, START, names)
    addresses = [symbols[k] for k in names]
    require(sha(source.read_bytes()) == SOURCE_SHA and len(code) == TABLE-START
            and addresses[0] == START+1 and addresses == sorted(set(addresses))
            and all(a & 1 and START < a < TABLE for a in addresses)
            and struct.pack('<5I', 0x0210F1F0, TABLE, PAIRS, FONTS, CACHE) in code,
            'assembly layout')
    return code, symbols


def check_bridge(image, bridge):
    # Zero bytes alone do not prove that the linked bridge ends here.
    data = bridge['data']
    require(bridge['base'] == BRIDGE and len(data) <= START-BRIDGE
            and image.arm(BRIDGE, len(data)) == data, 'linked bridge extent')


def compact_bridge_edit(image, bridge):
    """Reduce the two role sizes without moving the native dispatch entries."""
    data = bridge['data']
    require(bridge['base'] == BRIDGE and len(data) == 9736 <= START-BRIDGE
            and all(bridge['symbols'].get(k) == v for k,v in BRIDGE_EXPORTS.items())
            and sha(image.arm(BRIDGE, CAPACITY)) == BRIDGE_SHA
            and sha(data.ljust(CAPACITY, b'\0')) == COMPACT_BRIDGE_SHA,
            'heap bridge preimage, size, entry point or build')
    return 'heap38-bridge', image.offset(BRIDGE, len(data)), data


def _inspect(image, compiled, modes, installed, compact_heap=False):
    require(modes and modes <= MODES, 'unexpected mode')
    code, entries = compiled
    data = code + _metadata(image)
    require(START+len(data) == CACHE and CACHE+CACHE_BYTES <= BRIDGE+CAPACITY,
            'resident extent')
    bridge = image.arm(BRIDGE, CAPACITY)
    expected = data if installed else bytes(len(data))
    require(bridge[START-BRIDGE:CACHE-BRIDGE] == expected
            and sha(bridge[:START-BRIDGE] + bytes(BRIDGE+CAPACITY-START))
            == (COMPACT_BRIDGE_SHA if compact_heap else BRIDGE_SHA)
            and not any(bridge[CACHE-BRIDGE:]) and not any(image.arm(BRIDGE+CAPACITY, 16)),
            'resident bridge, cold cache or guard')
    changes = [('menu-readers', image.offset(START, len(data)), data)]
    for base, size, digest in READERS:
        original = bytearray(image.arm(base, size))
        for mode, site, old, name in SITES:
            if not base <= site <= base+size-4:
                continue
            offset = site-base
            branch = bl_thumb(site, entries[name])
            before = bytes.fromhex(old)
            wanted = branch if installed and mode in modes else before
            require(original[offset:offset+4] == wanted, f'{name} at {site:#x}')
            original[offset:offset+4] = before
            if mode in modes:
                changes.append((f'{name}-{site:08x}', image.offset(site, 4), branch))
        require(sha(original) == digest, 'reader identity')
    require(len(changes) == 1 + sum(mode in modes for mode, *_ in SITES), 'reader count')
    return changes


def edits(image, compiled, modes, *, compact_heap=False):
    return _inspect(image, compiled, modes, False, compact_heap)


def verify(image, compiled, modes, *, compact_heap=False):
    _inspect(image, compiled, modes, True, compact_heap)
