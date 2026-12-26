"""Build or reproduce the five 1.3.6 images from the published 1.3.5 games."""
import argparse
import json
import os
from pathlib import Path
import struct
import tempfile
import zlib

from ndspy.narc import NARC
from distribution.release_series import R1
from sgp12.rom import sha
from . import field_landing, field_transition
from . import guide_content, mechanics_stages, menu_patch, ui_verify
from . import release_134 as common, update as previous

BASE = previous.VERSION
VERSION = R1[R1.index(BASE) + 1]
LANGUAGES = common.LANGUAGES
MANIFEST = common.DISTRIBUTION / f'game-{VERSION}.json'
require = previous.require


def labels(image, language):
    previous.read_labels(image, BASE)
    before, after = previous.label(BASE), previous.label(VERSION)
    widths = NARC(image.file(145)).files[0][0x7f50:]
    require(len(widths) == 509 and all(widths[a-1] == widths[b-1] > 0
            for a, b in zip(struct.unpack('<7H', before)[:-1], struct.unpack('<7H', after)[:-1])),
            'version glyph advances')
    graphics = previous.identity.container.membri(image.raw)[15][0]
    address = previous.onboarding.ADDRESS
    bank = image.arm(address, previous.onboarding.SIZE)
    return [('title', graphics+848, previous.tiles(VERSION)),
            ('continue', image.offset(address, len(bank)), common.onboarding_bank(bank, before, after)),
            *common._settings_edits(image, language, before, after)]


def finalize(image, changes):
    """Derive the shared Options and Guide CRC once, after all overlay edits."""
    ordered = menu_patch.ordered(image.raw, changes)
    start, size = image.y9, image.y9_bytes
    table = bytearray(image.chunk(start, size))
    seed = image.offset(previous.MODULE + 17*4, 4)
    old = image.chunk(seed, 4)
    require(len(table) == size == 129*32 and old == struct.pack('<I', zlib.crc32(table)),
            'menu overlay table preimage')
    for name, pos, block in ordered:
        end = pos + len(block)
        require(end <= seed or pos >= seed+4, 'menu CRC already owned by ' + name)
        if end <= start or pos >= start+size:
            continue
        require(start <= pos and end <= start+size, 'crosses overlay table at ' + name)
        table[pos-start:end-start] = block
    new = struct.pack('<I', zlib.crc32(table))
    if old == new:
        return ordered
    return menu_patch.ordered(image.raw, ordered + [('menu-y9-crc', seed, new)])


def check_menus(image, language):
    """Read the three resident descriptors back from the actual cartridge."""
    mechanics_stages.check_ui_seeds(image.raw)
    module = struct.unpack('<24I', image.arm(previous.MODULE, 96))
    overlay, base = previous.OVERLAY, previous.ADDRESS
    packed, code = image.file(overlay), image.overlay(overlay)
    end = base + len(code)
    top, bottom = image.files[overlay]
    # Mirror the loader's extent checks even if a descriptor and FAT agree
    # on an invalid range. The bridge assigns role and generation at runtime.
    require(0x200 <= len(image.raw) <= 0x20000000 and
            0x200 <= image.y9 and image.y9 + image.y9_bytes <= len(image.raw) and
            0x200 <= top < bottom <= len(image.raw) and bottom-top == len(packed) and
            (bottom <= image.y9 or image.y9 + image.y9_bytes <= top) and
            8 <= len(packed) <= len(code) and 0x280 <= len(code) <= 0x10000 and
            not (image.y9 | len(packed) | len(code)) & 3, 'menu module bounds')
    packed_size = 0x01000000 | len(packed)
    row = (overlay, base, len(code), 0, end, end, overlay, packed_size)
    # The scene exports and overlay are inherited unchanged from the authenticated 1.3.5 input.
    require(image.records[overlay] == row and sha(code) == previous.PAYLOAD and
            module[:17] == (mechanics_stages.MODULE_MAGIC, 2, 0, 0, overlay, overlay, base,
                            len(code), 0, end, end, packed_size, zlib.crc32(code),
                            0xC771, 0xD0D1, 0xD51D, zlib.crc32(packed)) and module[23] == 129,
            'menu module descriptor')
    locale = LANGUAGES.index(language)
    archive = image.file(common.SETTINGS_FILE)
    member = NARC(archive).files[common.SETTINGS_MEMBER]
    widths = NARC(image.file(145)).files[0][0x7F50:]
    settings = struct.unpack('<16I', image.arm(common.SETTINGS_CONFIG, 64))
    require(archive[35380:] == member and settings == (
        0x32435255, 2, locale, len(archive), 468, 51, 35380, len(member), 48320,
        zlib.crc32(archive[:468]), zlib.crc32(member), zlib.crc32(widths), 509, 64, 7, 0),
        'menu settings descriptor')
    messages = image.file(156)
    guide = NARC(messages).files[829]
    require(messages[-len(guide):] == guide and
            struct.unpack('<16I', image.arm(mechanics_stages.GUIDE_SEED, 64)) == (
                0x31435247, 1, locale, 0, 156, *image.files[156], len(image.raw), len(messages),
                len(messages)-len(guide), len(guide), zlib.crc32(guide), 4, 467, 0, 0),
            'menu guide descriptor')
    previous.heap_space(len(member), len(guide))


def assemble(work, charmap):
    """Verify the common build input before assembling the field helpers."""
    require(sha(charmap.read_bytes()) == guide_content.CHARMAP_SHA256, 'charmap identity')
    core, symbols = field_transition.assemble(work)
    field = (field_transition.connect_passage(core), symbols, field_transition.assemble_collision(work),
             field_transition.assemble_passage(work), field_transition.assemble_window(work),
             field_transition.assemble_pose(work))
    return field, field_landing.assemble(work)


def edits(image, language, parts):
    """One edit list for composition, preflight and byte-for-byte reversal."""
    transition, landing = parts
    changes = finalize(image, labels(image, language) + field_transition.edits(image, transition) +
                       field_landing.edits(image, landing))
    expected = {'title', 'continue', 'plus-settings-version', 'plus-settings-member-crc',
                'field-models', 'field-helpers', 'field-end', 'field-size', 'field-moves',
                'landing', 'field-transfer', 'surf-passage', 'menu-y9-crc'}
    require(len(changes) == len(expected) and {key for key, _, _ in changes} == expected,
            'unexpected field edit set')
    return changes


def compose(before, language, parts):
    common._authenticate(before, language, BASE)
    image = ui_verify.Image(before)
    check_menus(image, language)
    changes = edits(image, language, parts)
    after = menu_patch.apply(before, changes)
    menu_patch.readback(before, after, changes)
    result = ui_verify.Image(after)
    previous.read_labels(result, VERSION)
    check_menus(result, language)
    (code, symbols, collision, passage, window, pose), (move_code, _) = parts
    require(result.arm(field_landing.START, len(move_code)) == move_code and
            sha(result.overlay(2)) == field_landing.AFTER, "installed move overlay")
    require(result.arm(field_transition.START, len(code)) == code and
            result.arm(field_transition.TRANSFER, len(collision)) == collision and
            result.arm(field_transition.PASSAGE, len(passage)) == passage and
            result.records[1][7] == 0x01000000 | len(result.file(1)) and
            result.overlay(1) == field_transition.stream_scene(image.overlay(1), symbols, window, pose),
            'installed field code')
    return after


def build(inputs, output, *, charmap, verify_only=False):
    """Authenticate before assembling. Never update targets piecemeal."""
    require(sha(charmap.read_bytes()) == guide_content.CHARMAP_SHA256, 'charmap identity')
    require(not output.is_symlink() and (output.is_dir() if verify_only else not output.exists()),
            'candidate output directory')
    for lang in LANGUAGES:
        common._authenticate((inputs / f'{lang}.nds').read_bytes(), lang, BASE)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)
        parts = assemble(stage, charmap)
        targets = {}
        for lang in LANGUAGES:
            name = lang + '.nds'
            after = compose((inputs / name).read_bytes(), lang, parts)
            targets[lang] = dict(name=f'Sacred Gold Plus {VERSION} {lang}.nds',
                                 sha256=sha(after), bytes=len(after))
            source = output if verify_only else stage
            if not verify_only:
                (stage / name).write_bytes(after)
            require((source / name).read_bytes() == after, lang + ' disk readback')
            del after
        contract = dict(schema=1, version=VERSION, status='candidate-static-validated', targets=targets)
        if MANIFEST.exists() or verify_only:
            require(json.loads(MANIFEST.read_text()) == contract, 'game contract mismatch')
        if verify_only:
            require(json.loads((output / MANIFEST.name).read_text()) == contract,
                    'output contract mismatch')
        else:
            (stage / MANIFEST.name).write_text(json.dumps(contract, indent=2)+'\n')
            os.rename(stage, output)
        return contract


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build', 'verify'))
    parser.add_argument('inputs', type=Path)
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
