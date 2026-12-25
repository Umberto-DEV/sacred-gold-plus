"""Build and check 1.3.4 from the exact published 1.3.3 ROM of one language."""

import argparse
import json
import os
from pathlib import Path
import struct
import tempfile
import zlib

from ndspy.narc import NARC
from sgp12.blz import blz_decomprimi
from sgp12.rom import sha
from . import identity, onboarding_version, ui_resource_verify, ui_verify


DISTRIBUTION = Path(__file__).resolve().parents[1] / 'distribution'
LANGUAGES = ('EN', 'IT', 'FR', 'ES', 'DE')
VERSION = '1.3.4'
LABEL = 'V' + VERSION
GLYPHS = identity.GLYPHS | {
    '4': ('00010', '00110', '01010', '10010', '11111', '00010', '00010'),
}

# Native font indices from the authenticated HGSS charmap.
PREVIOUS_VERSION = struct.pack('<7H', 0x140, 0x122, 0x1AE, 0x124, 0x1AE, 0x124, 0xFFFF)
CURRENT_VERSION = PREVIOUS_VERSION[:-4] + struct.pack('<HH', 0x125, 0xFFFF)
GAME_NAME = struct.pack('<17H', 0x13D, 0x145, 0x147, 0x156, 0x149, 0x148, 0x1DE,
                        0x131, 0x153, 0x150, 0x148, 0x1DE, 0x13A, 0x150, 0x159, 0x157, 0x1DE)

SETTINGS_FILE = 167  # a/0/3/8
SETTINGS_MEMBER = 51
SETTINGS_CONFIG = 0x023D7BC0

SELL_OVERLAY = 15
SELL_CALL = 0x021FD744
SELL_CALL_PREIMAGE = bytes.fromhex('0f209521002201ab0af644f9')
SELL_SCREEN_ARCHIVE = 144  # a/0/1/5, native NARC ID 15
SELL_SCREEN_MEMBER = 53
SELL_PACKED_IMMEDIATE = 0x30BC
SELL_PACKED_PREIMAGE = '51f8a051a5483c1e30a641918542e31e128a8b4be737edeab911e71c192a084e'
SELL_PACKED_POSTIMAGE = '251b08db2ee8aa7f06d2866a48b97af7f766edecc25fe069b2e64d18e7166969'


def _need(condition, reason):
    if not condition:
        raise ValueError(reason)


def title_pixels():
    return identity.pixels(LABEL, GLYPHS)


def onboarding_bank(bank, previous=PREVIOUS_VERSION, current=CURRENT_VERSION):
    strings = onboarding_version.parse(bank)
    index = onboarding_version.TITLE_ID
    _need(strings[index] == GAME_NAME + previous, 'Continue title preimage')
    strings[index] = GAME_NAME + current
    return onboarding_version.pack(strings)


def settings_member(member, previous=PREVIOUS_VERSION, current=CURRENT_VERSION):
    _need(len(member) >= 48448 and member[:8] == b'UIR2\x02\x00\x80\x00',
          'Plus Settings member header')
    directory, count, table_bytes, data, data_bytes, fmt, size, reserved = struct.unpack_from('<8I', member, 96)
    _need(directory == 48448 and 493 <= count <= 1024 and table_bytes == 8 * count
          and data == directory + table_bytes and data <= data + data_bytes <= len(member)
          and (fmt, size, reserved) == (1, 8, 0), 'Plus Settings text directory')
    entries = struct.iter_unpack('<HHI', member[directory:data])
    targets = [(units, offset) for key, units, offset in entries if key == 2]
    _need(len(targets) == 1, 'Plus Settings version key')
    units, offset = targets[0]
    end = offset + 2 * units
    _need(data <= offset <= end <= data + data_bytes and offset % 2 == 0
          and member[offset:end] == previous and len(previous) == len(current), 'Plus Settings title preimage')
    return member[:offset] + current + member[end:]


def mart_sell_call(code):
    _need(code == SELL_CALL_PREIMAGE, 'Poké Mart Sell call preimage')
    # Thumb movs r1,#53 restores the screen member argument. The inherited Bag
    # expansion used #149 for the relocated name array at other call sites.
    return code[:2] + bytes([SELL_SCREEN_MEMBER]) + code[3:]


def _mart_sell_edit(image):
    archive = NARC(image.file(SELL_SCREEN_ARCHIVE))
    _need(len(archive.files) == 95 and sha(archive.files[SELL_SCREEN_MEMBER]) ==
          '46b0bec963f4b8895baab7ca1e26c8ade55be70ca5ec2002e9ac5c2b158f4825',
          'Poké Mart Sell screen archive')
    start, end = image.files[SELL_OVERLAY]
    packed = image.chunk(start, end - start)
    _need(len(packed) == 22884 and sha(packed) == SELL_PACKED_PREIMAGE,
          'Poké Mart Sell overlay preimage')
    expanded = image.overlay(SELL_OVERLAY)
    offset = SELL_CALL - image.records[SELL_OVERLAY][1]
    call_end = offset + len(SELL_CALL_PREIMAGE)
    call = mart_sell_call(expanded[offset:call_end])
    expected = expanded[:offset] + call + expanded[call_end:]
    suffix = SELL_PACKED_IMMEDIATE + 1
    corrected = packed[:SELL_PACKED_IMMEDIATE] + call[2:3] + packed[suffix:]
    _need(sha(corrected) == SELL_PACKED_POSTIMAGE
          and blz_decomprimi(corrected, len(expected)) == expected,
          'Poké Mart Sell overlay readback')
    return ('mart-sell-screen-member', start + SELL_PACKED_IMMEDIATE, call[2:3])


def _settings_edits(image, language, previous=PREVIOUS_VERSION, current=CURRENT_VERSION):
    archive = image.file(SETTINGS_FILE)
    spans, _, data, base = ui_resource_verify._archive(archive)
    _need(len(spans) == SETTINGS_MEMBER + 1 and spans[SETTINGS_MEMBER] == (34912, len(data)),
          'Plus Settings archive geometry')
    start = spans[SETTINGS_MEMBER][0]
    old_member = data[start:]
    updated = settings_member(old_member, previous, current)
    descriptor = image.arm(SETTINGS_CONFIG, 64)
    expected = struct.pack('<16I', 0x32435255, 2, LANGUAGES.index(language), len(archive),
                           base, SETTINGS_MEMBER, base + start, len(old_member), 48320,
                           zlib.crc32(archive[:base]), zlib.crc32(old_member),
                           struct.unpack_from('<I', old_member, 56)[0], 509, 64, 7, 0)
    _need(descriptor == expected, 'Plus Settings descriptor preimage')
    crc_offset = image.offset(SETTINGS_CONFIG + 40, 4)
    member_offset = image.files[SETTINGS_FILE][0] + base + start
    return [('plus-settings-version', member_offset, updated),
            ('plus-settings-member-crc', crc_offset, struct.pack('<I', zlib.crc32(updated)))]


def _edits(image, language):
    (graphics_offset, graphics), (_, tilemap) = identity.container.membri(image.raw).values()
    _need(len(graphics) == 3136 and len(tilemap) == 1572
          and sha(graphics[848:1232]) == identity.LABEL_SHA256
          and tilemap[1446:1458] == bytes.fromhex('19701a701b701c701d701e70')
          and tilemap[1510:1522] == bytes.fromhex('1f7020702170227023702470'), 'title tiles preimage')
    widths = NARC(image.file(145)).files[0][0x7F50:]
    _need(len(widths) == 509 and widths[0x124 - 1] == widths[0x125 - 1] > 0,
          'version digits must have matching native glyph advance')
    address, size = onboarding_version.ADDRESS, onboarding_version.SIZE
    return sorted([_mart_sell_edit(image), ('title-version-tiles', graphics_offset + 848, title_pixels()),
                   ('continue-version', image.offset(address, size), onboarding_bank(image.arm(address, size))),
                   *_settings_edits(image, language)], key=lambda row: row[1])


def _authenticate(data, language, version):
    _need(language in LANGUAGES, 'unknown language')
    contract = json.loads((DISTRIBUTION / f'game-{version}.json').read_text(encoding='utf-8'))
    pin = contract['targets'][language]
    digest = sha(data)
    _need((len(data), digest) == (pin['bytes'], pin['sha256']), f'{language} {version} ROM identity')
    return digest


def _verify_edits(before, after, edits):
    _need(len(before) == len(after), 'ROM geometry changed')
    position = 0
    deltas = []
    for label, offset, expected in edits:
        end = offset + len(expected)
        _need(position <= offset < end <= len(before), f'overlapping or invalid edit: {label}')
        _need(after[position:offset] == before[position:offset], f'unowned ROM edit before {label}')
        old = before[offset:end]
        _need(after[offset:end] == expected and old != expected, f'{label} installed readback')
        deltas.append({'name': label, 'offset': offset, 'bytes': len(expected),
                       'changed_bytes': sum(a != b for a, b in zip(old, expected))})
        position = end
    _need(after[position:] == before[position:], 'unowned ROM edit after final span')
    return deltas


def apply(before, language):
    """Compose a successor in memory from a matching published predecessor."""
    _authenticate(before, language, '1.3.3')
    edits = _edits(ui_verify.Image(before), language)
    after = bytearray(before)
    for _, offset, value in edits:
        after[offset:offset + len(value)] = value
    result = bytes(after)
    _verify_edits(before, result, edits)
    return result


def verify(before, after, language):
    """Verify exact input and output pins and the complete extent of changes."""
    previous_sha = _authenticate(before, language, '1.3.3')
    current_sha = _authenticate(after, language, VERSION)
    deltas = _verify_edits(before, after, _edits(ui_verify.Image(before), language))
    installed = ui_verify.Image(after)
    offset = SELL_CALL - installed.records[SELL_OVERLAY][1]
    code = installed.overlay(SELL_OVERLAY)[offset:offset + len(SELL_CALL_PREIMAGE)]
    _need(code == mart_sell_call(SELL_CALL_PREIMAGE), 'installed Poké Mart Sell screen call')
    return {'schema': 1, 'version': VERSION, 'language': language, 'input_sha256': previous_sha,
            'output_sha256': current_sha, 'output_bytes': len(after), 'changed_regions': deltas}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('build', 'verify'))
    parser.add_argument('--language', required=True, choices=LANGUAGES)
    parser.add_argument('--input', required=True, type=Path, help='owned, published 1.3.3 ROM')
    parser.add_argument('--output', required=True, type=Path, help='1.3.4 ROM; build requires a fresh path')
    args = parser.parse_args(argv)
    try:
        before = args.input.read_bytes()
        if args.command == 'verify':
            receipt = verify(before, args.output.read_bytes(), args.language)
        else:
            after = apply(before, args.language)
            receipt = verify(before, after, args.language)
            # Publish the checked bytes in one step and refuse existing paths.
            with tempfile.TemporaryDirectory(dir=args.output.parent) as directory:
                staged = Path(directory) / 'candidate.nds'
                staged.write_bytes(after)
                os.link(staged, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
