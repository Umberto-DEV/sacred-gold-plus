"""Compile shared UI and field routines once and verify each localized successor."""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import tempfile
import zlib

from ndspy import codeCompression
from ndspy.narc import NARC
from distribution.release_series import R1
from sgp12.rom import sha
from . import identity, onboarding_version as onboarding, release_134 as previous
from . import bag_order, field_atmosphere, guide_content, menu_patch, menu_reads, overworld, player_text
from . import ui_compile, ui_resource, ui_verify

# The two readers are admitted together. The isolated sprite setter is trial-only.
MENU_FEATURES = ('glyphs', 'archives', 'pockets', 'bag', 'shiny')
BASE = previous.VERSION
VERSION = R1[R1.index(BASE) + 1]
LANGUAGES = previous.LANGUAGES
CONFIG = dict(schema=1, kind='test-candidate', scene_work_calls=64,
              scene_glyph_budget=8, scene_last_start_line=240)
GLYPHS = previous.GLYPHS | {
    '0': ('01110','10001','10011','10101','11001','10001','01110'),
    '5': ('11111','10000','10000','11110','00001','00001','11110'),
    '6': ('01110','10000','10000','11110','10001','10001','01110'),
    '7': ('11111','00001','00010','00100','01000','01000','01000'),
    '8': ('01110','10001','10001','01110','10001','10001','01110'),
    '9': ('01110','10001','10001','01111','00001','00001','01110'),
}
MODULE = 0x023D7B60
SHINY = 0x023CB1B0
OVERLAY = 54
ADDRESS = 0x021E5900
PREIMAGE = 'ba1287fcd41a10c58ad05da6b2f4c8cd8d4880f31dfcfef432c35ce262742d76'
PAYLOAD = 'e78fa7f4710ea6af94d8bfdeaa86dba56dcbe9038b88a149f93ab969f5fbe05b'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def label(version):
    """The two native labels share a fixed six-character slot and EOS."""
    require(re.fullmatch(r'[0-9]\.[0-9]\.[0-9]', version), 'version requires new layout')
    return struct.pack('<7H', 0x140, *(0x1ae if c == '.' else 0x121 + int(c)
                                      for c in version), 0xffff)


def tiles(version):
    label(version)
    return identity.pixels('V' + version, GLYPHS)


def read_labels(image, version):
    (_, graphics), (_, tilemap) = identity.container.membri(image.raw).values()
    require(len(graphics) == 3136 and graphics[848:1232] == tiles(version)
            and len(tilemap) == 1572 and tilemap[1446:1458] == bytes.fromhex('19701a701b701c701d701e70')
            and tilemap[1510:1522] == bytes.fromhex('1f7020702170227023702470'), 'title and map')
    words = onboarding.parse(image.arm(onboarding.ADDRESS, onboarding.SIZE))
    require(words[onboarding.TITLE_ID] == previous.GAME_NAME + label(version), 'Continue label')
    member = NARC(image.file(previous.SETTINGS_FILE)).files[previous.SETTINGS_MEMBER]
    count = struct.unpack_from('<I', member, 100)[0]
    entries = [struct.unpack_from('<HHI', member, 48448 + 8*i) for i in range(count)]
    offsets = [(n, offset) for key, n, offset in entries if key == 2]
    require(len(offsets) == 1 and offsets[0][0] == 7 and
            member[offsets[0][1]:offsets[0][1]+14] == label(version) and
            image.arm(previous.SETTINGS_CONFIG+40, 4) == struct.pack('<I', zlib.crc32(member)),
            'Settings label or CRC')


# Only these two 1.3.4 translations still pointed to the retired SELECT page.
HINTS = {'EN': ('Change them in OPTIONS', ' with SELECT'),
         'IT': ('Si cambiano dalle OPZIONI', ' con SELECT')}


def hint(text):
    codes = {c: 0x12b + i for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz')}
    codes.update({' ': 0x1de, '.': 0x1ae})
    return struct.pack(f'<{len(text)+1}H', *(codes[c] for c in text), 0xffff)


def migration(bank, language, before, after):
    updated = previous.onboarding_bank(bank, before, after)
    if language not in HINTS:
        return updated
    words = onboarding.parse(updated)
    text, obsolete = HINTS[language]
    require(words[25] == hint(text + obsolete + '.'), 'unexpected Continue hint')
    words[25] = hint(text + '.')
    return onboarding.pack(words)


def resize_last(image, file_id, index, payload):
    """Shorten the last NARC member. Earlier members and physical file starts stay fixed."""
    raw = image.file(file_id)
    spans, _, data, base = previous.ui_resource_verify._archive(raw)
    require(index == len(spans)-1 and spans[index][1] == len(data), 'not the last member')
    offset = base + spans[index][0]
    size = offset + len(payload)
    require(size < len(raw) and size % 4 == 0, 'expected smaller aligned text resource')
    out = bytearray(raw[:offset]) + payload
    for pos, value in ((8, size), (32+8*index, size-base), (base-4, size-base+8)):
        struct.pack_into('<I', out, pos, value)
    parsed, _, contents, header = previous.ui_resource_verify._archive(bytes(out))
    require(parsed[:-1] == spans[:-1] and header == base and
            contents[:spans[index][0]] == data[:spans[index][0]] and
            NARC(bytes(out)).files[index] == payload, 'NARC text readback')
    start, end = image.files[file_id]
    return out, [(f'archive-{file_id}', start, bytes(out).ljust(end-start, b'\0')),
                 (f'fat-{file_id}', image.fat+8*file_id+4, struct.pack('<I', start+size))]


def heap_space(ui_bytes, guide_bytes):
    """Free payload in each heap 38 after all scene allocations, in bytes."""
    require(0 < ui_bytes <= ui_resource.MAX_MEMBER_BYTES and
            0 < guide_bytes <= guide_content.CAP and not (ui_bytes | guide_bytes) & 3,
            'unaligned or invalid menu resource size')
    # scene.c uses ui_bg_create for both pages. Five roots, including the
    # two tile buffers. The Guide keeps the UI resource alive for its font.
    bg = (360, 2048, 2048, 21120, 21120)

    def available(capacity, *blocks):
        # 56-byte heap, one 16-byte free header and a pair of 16-byte
        # native and game headers per live block. Each block is aligned.
        return capacity - 56 - 16 - sum(32 + size for size in blocks)

    settings = available(0x20000, 6208, ui_bytes, 256, *bg)
    guide = available(0x38000, 4996, ui_bytes, guide_bytes, 1024, *bg)
    require(min(settings, guide) >= 8192, 'insufficient menu heap space')
    return settings, guide


def localized_edits(image, language, before, after, encode, widths):
    tips, pages = player_text.compile_text(language, encode, widths)
    # Authenticate the original settings member, version and descriptor first.
    (_, _, old), _ = previous._settings_edits(image, language, before, after)
    config = list(struct.unpack('<16I', image.arm(previous.SETTINGS_CONFIG, 64)))
    count = struct.unpack_from('<I', old, 100)[0]
    entries = {}
    for key, n, pos in struct.iter_unpack('<HHI', old[48448:48448+count*8]):
        entries[key] = struct.unpack_from(f'<{n}H', old, pos)
    require(len(entries)==count and tips.keys() <= entries.keys(), 'settings text IDs')
    species = {key-4096:entries.pop(key) for key in range(4097,4590)}
    assets = old[128:48448]
    require(ui_resource._pack_member(language, assets, species, entries, config[11]) == old,
            'noncanonical settings preimage')
    entries.update(tips)
    member = ui_resource._pack_member(language, assets, species, entries, config[11])
    archive, edits = resize_last(image, previous.SETTINGS_FILE, previous.SETTINGS_MEMBER, member)
    config[3], config[7] = len(archive), len(member)
    config[9:11] = zlib.crc32(archive[:config[4]]), zlib.crc32(member)
    edits.append(('settings-config', image.offset(previous.SETTINGS_CONFIG,64), struct.pack('<16I',*config)))

    address = 0x023D7C00
    config = list(struct.unpack('<16I', image.arm(address,64)))
    original = bytes(NARC(image.file(156)).files[829])
    require(config == [0x31435247,1,LANGUAGES.index(language),0,156,*image.files[156],len(image.raw),
            len(image.file(156)),len(image.file(156))-len(original),len(original),zlib.crc32(original),
            4,467,0,0], 'guide descriptor preimage')
    graph = guide_content.read_content(original)
    training = {e['id']:e for c in graph if c['id']==4 for e in c['entries']}
    for key, content in pages.items():
        require({p['reference'] for p in training[key]['pages']} == {p['reference'] for p in content},
                'changed Guide link')
        training[key]['pages'] = content
    guide = guide_content.pack_graph(graph)
    heap_space(len(member), len(guide))
    archive, extra = resize_last(image, 156, 829, guide)
    config[6], config[8] = config[5]+len(archive), len(archive)
    config[10:12] = len(guide), zlib.crc32(guide)
    return edits + extra + [('guide-config', image.offset(address,64), struct.pack('<16I',*config))]


def version_edits(image, language, old, new, encode):
    read_labels(image, old)
    before, after = label(old), label(new)
    widths = NARC(image.file(145)).files[0][0x7f50:]
    require(len(widths) == 509 and all(widths[a-1] == widths[b-1] > 0
            for a, b in zip(struct.unpack('<7H', before)[:-1], struct.unpack('<7H', after)[:-1])),
            'version glyph advances')
    graphics = identity.container.membri(image.raw)[15][0]
    bank = image.arm(onboarding.ADDRESS, onboarding.SIZE)
    return [('title', graphics+848, tiles(new)),
            ('continue', image.offset(onboarding.ADDRESS, len(bank)),
             migration(bank, language, before, after)),
            *localized_edits(image, language, before, after, encode, widths)]


def compile_ui(scratch):
    parts = ui_compile.compile_payloads(CONFIG, scratch, successor=True, compact_heap=True)
    require(sha(parts['dynamic54']['data']) == PAYLOAD, 'unexpected UI payload')
    parts['field'] = overworld.compile_field(scratch)
    parts['readers'] = menu_reads.compile_readers(scratch)
    parts['pockets'] = bag_order.compile_pockets(scratch)
    return parts


def symbol_list(part, names):
    return [part['symbols'][name] for name in names]


def overlay_edits(image, parts):
    """Stay in the predecessor's extent. Retire the unused packed suffix."""
    for name in ('physical', 'training'):
        part = parts[name]
        require(image.arm(part['base'], len(part['data'])) == part['data'], name + ' resident ABI')
    code = parts['dynamic54']['data']
    start, end = image.files[OVERLAY]
    packed = codeCompression.compress(code)
    require(sha(image.overlay(OVERLAY)) == PREIMAGE and sha(code) == PAYLOAD
            and 0 < len(code) <= 65536 and len(packed) <= end-start
            and not (len(packed) | len(code)) & 3, 'UI module preimage, size or alignment')
    size = len(code)
    row = struct.pack('<8I', OVERLAY, ADDRESS, size, 0, ADDRESS+size, ADDRESS+size,
                      OVERLAY, 0x01000000 | len(packed))
    y9 = bytearray(image.chunk(image.y9, image.y9_bytes))
    # The resident UI loader verifies the CRC of the entire final table.
    struct.pack_into('<I', y9, 32+28, overworld.scene_size_word(image))
    y9[32*OVERLAY:32*(OVERLAY+1)] = row
    entries = [v-ADDRESS for v in symbol_list(parts['scene'], ('ui_scene_init','ui_scene_main','ui_scene_exit'))]
    callbacks = symbol_list(parts['shiny'], ('sgp_shiny_ui_peek','sgp_shiny_ui_prepare','sgp_shiny_ui_commit'))
    require(len(set(entries)) == 3 and all(n & 1 and 0 < n < size for n in entries)
            and all(a & 1 and parts['shiny']['base'] <= a < ADDRESS+size for a in callbacks),
            'UI entry points')
    module = struct.pack('<24I', 0x314d4955, 2, 0, 0, 54, 54, ADDRESS, size, 0,
                         ADDRESS+size, ADDRESS+size, 0x01000000 | len(packed),
                         zlib.crc32(code), *entries, zlib.crc32(packed), zlib.crc32(y9),
                         image.y9, image.y9_bytes, len(image.raw), start, start+len(packed), 129)
    return [menu_reads.compact_bridge_edit(image, parts['bridge']),
            ('overlay54', start, packed.ljust(end-start, b'\0')),
            ('overlay54-end', image.fat+8*OVERLAY+4, struct.pack('<I', start+len(packed))),
            ('overlay54-record', image.y9+32*OVERLAY, row),
            ('module', image.offset(MODULE, 96), module),
            ('shiny-callbacks', image.offset(SHINY, 12), struct.pack('<3I', *callbacks))]


def compose(before, language, parts, encode=None):
    field, initial = _compose_base(before, language, parts, encode)
    result, changes = menu_patch.install(field, MENU_FEATURES, parts, pocket_owner=bag_order,
                                         compact_heap=True)
    _check_passes(initial, changes)
    _verify_shared(result, language, parts)
    return result


def _check_passes(initial, changes):
    """Only these four calls may replace bytes verified in the field pass."""
    expected = {
        ('field-02007352', 'lookup-0200735e', 12, 4),
        ('field-02007742', 'pair-02007748', 6, 4),
        ('field-020077b2', 'pair-020077b8', 6, 4),
        ('field-0200780c', 'pair-02007812', 6, 4),
    }
    found = {(owner, row['name'], row['offset']-base, row['bytes'])
             for owner, base, data in initial for row in changes
             if row['offset'] < base+len(data) and base < row['offset']+row['bytes']}
    require(found == expected, 'unexpected overlap between field and menu changes')


def _compose_base(before, language, parts, encode):
    previous._authenticate(before, language, BASE)
    image = ui_verify.Image(before)
    edits = version_edits(image, language, BASE, VERSION, encode) + overlay_edits(image, parts)
    edits += overworld.edits(image, parts['field'])
    edits += overworld.fieldbook_edits(image, parts['fieldbook'])
    edits += field_atmosphere.edits(image)
    changes = menu_patch.ordered(before, edits)
    after = menu_patch.apply(before, changes)
    menu_patch.readback(before, after, changes)
    overworld.verify(ui_verify.Image(after), parts['field'])
    return after, changes


def _verify_shared(after, language, parts):
    image = ui_verify.Image(after)
    read_labels(image, VERSION)
    menu_reads.check_bridge(image, parts['bridge'])
    heap_space(len(NARC(image.file(previous.SETTINGS_FILE)).files[previous.SETTINGS_MEMBER]),
               len(NARC(image.file(156)).files[829]))
    field_atmosphere.verify(image)
    overworld.verify_fieldbook(image, parts['fieldbook'])
    if language in HINTS:
        bank = onboarding.parse(image.arm(onboarding.ADDRESS, onboarding.SIZE))
        require(bank[25] == hint(HINTS[language][0] + '.'), 'installed Continue hint')
    words = struct.unpack('<24I', image.arm(MODULE, 96))
    code = image.overlay(OVERLAY)
    require(sha(code) == PAYLOAD and code == parts['dynamic54']['data']
            and image.records[54][1:6] == (ADDRESS,len(code),0,ADDRESS+len(code),ADDRESS+len(code))
            and words[12] == zlib.crc32(code) and words[16] == zlib.crc32(image.file(54))
            and words[17] == zlib.crc32(image.chunk(image.y9, image.y9_bytes))
            and words[20:23] == (len(after), *image.files[54]), 'installed overlay or loader checksums')
    require(image.arm(previous.SETTINGS_CONFIG+8, 4) == struct.pack('<I', LANGUAGES.index(language)),
            'installed locale')


def build(inputs, output, *, charmap, verify_only=False):
    """Validate all inputs before compilation, never replace an existing build."""
    require(sha(charmap.read_bytes())==guide_content.CHARMAP_SHA256, 'charmap identity')
    codec = ui_compile.module(ui_compile.SOURCE/'features/options/tools/codifica_testo.py', 'successor_codec')
    table, _ = codec.carica_charmap(charmap)
    def encode(text):
        return codec.codifica(text, table)

    manifest = previous.DISTRIBUTION / f'game-{VERSION}.json'
    if not verify_only:
        require(not output.exists() and not output.is_symlink(), 'output already exists')
    for lang in LANGUAGES:
        previous._authenticate((inputs / f'{lang}.nds').read_bytes(), lang, BASE)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)
        parts = compile_ui(stage)
        targets = {}
        for lang in LANGUAGES:
            name = lang + '.nds'
            after = compose((inputs / name).read_bytes(), lang, parts, encode)
            targets[lang] = dict(name=f'Sacred Gold Plus {VERSION} {lang}.nds',
                                 sha256=sha(after), bytes=len(after))
            source = output if verify_only else stage
            if not verify_only:
                (stage / name).write_bytes(after)
            require((source / name).read_bytes() == after, lang + ' disk readback')
        contract = dict(schema=1, version=VERSION, status='candidate-static-validated', targets=targets)
        if manifest.exists() or verify_only:
            require(json.loads(manifest.read_text()) == contract, 'game contract mismatch')
        if not verify_only:
            (stage / manifest.name).write_text(json.dumps(contract, indent=2)+'\n')
            os.rename(stage, output)
        return contract


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build', 'verify'))
    parser.add_argument('inputs', type=Path, help='published inputs named EN.nds, IT.nds, FR.nds, ES.nds, DE.nds')
    parser.add_argument('output', type=Path)
    parser.add_argument('--charmap', required=True, type=Path)
    args = parser.parse_args()
    try:
        result = build(args.inputs, args.output, charmap=args.charmap, verify_only=args.action == 'verify')
    except (ValueError, OSError) as exc:
        parser.exit(1, str(exc)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
