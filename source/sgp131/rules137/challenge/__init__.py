"""Install the Challenge rules on the authenticated intermediate 1.3.7 build."""
from dataclasses import dataclass
import json
from pathlib import Path
import struct
import tempfile
import zlib

from ndspy.narc import NARC
from sgp12.rom import sha, bl_thumb
from sgp12.blz import blz_comprimi_ottimo, blz_decomprimi, ndspy_decomprimi_sicuro
from sgp131 import mechanics_stages, update, menu_patch
from sgp131.ui_verify import Image, _branch
from sgp131.rules137 import pack_scene, reservation, SCENE_SHA
from sgp131.rules137.regole import game_rules as iv
from sgp131.rules137.menu import rule_menu as prev
from .menu import rule_menu as menu
from .settings import variant
from . import native

INDEX = Path(__file__).resolve().parents[3] / 'distribution/intermediate-1.3.7.json'
MAN = '110b9067e6f3265112c98e90cf18c479816b913b0bb9a7bc4ae63f86a55cda1a'
HOOKS = ((0x223a0f8,0x2238a68,'enter'),(0x22384da,0x20748b8,'depart'),(0x02245cc6,0x0206e27c,'grow_stats'))

# Each image includes the complete three language-independent hooks, the
# localized text bank and the version labels of the existing candidate.
TARGETS = {
    'DE': 'c256b722fac5a35409fd243ab4c14141c38276b0c0cf70b8996e08682e7d2883',
    'EN': 'ed16cf63255f331b8eb99405ae62fb6609b3982bf16bf8d35b26804c319c63b1',
    'ES': '88665345b6505dfcd7ce20aad0dbcbb2bbfbce538f3e3e9c4ba85c7dabd8732b',
    'FR': 'ebec13ae833b35b41e7e7ee7c776e1d648a84dd227ea2427e184dbb2f018e19e',
    'IT': 'd2dbcc3e5d62c8199cc9f6fb3a0492c710927dad6196e1dff1bac6491f1a6a91',
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def authenticated(data, language):
    index = INDEX.read_bytes()
    check(sha(index) == MAN, 'unexpected 1.3.7 input manifest')
    check(language in TARGETS, 'unknown language')
    row = json.loads(index)['targets'][language]
    check(len(data) == row['bytes'] and sha(data) == row['sha256'],
          'expected unmodified 1.3.7 base for ' + language)
    return Image(data)


def scene12(image, exports):
    """Replace just the three known call sites. Preserve the compressed file length."""
    check(image.records[12] == iv.DIRECTORY and sha(image.file(12)) == iv.AFTER_PACKED,
          'base battle extent')
    data = bytearray(image.overlay(12))
    check(sha(data) == iv.AFTER, 'base battle body')
    for addr, original, sym in HOOKS:
        k = addr - iv.SCENE
        check(data[k:k+4] == bl_thumb(addr, original), 'base ' + sym)
        data[k:k+4] = bl_thumb(addr, exports[sym])
    data = bytes(data)
    packed = blz_comprimi_ottimo(data, bersaglio=iv.PACKED)
    check(len(packed) == iv.PACKED and
          blz_decomprimi(packed, len(data)) == ndspy_decomprimi_sicuro(packed, len(data)) == data,
          'overlay 12 dual decode or capacity')
    return packed, data


def scene54(image, code, info, packed):
    """Update the Options overlay, its file extent, directory, seed and callbacks together."""
    base, size = update.ADDRESS, len(code)
    check(sha(image.overlay(54)) == SCENE_SHA and sha(code) == info['digest']
          and 0 < info['shiny'] < size <= 65536, 'base and Challenge settings')
    for group, lo, hi in [(info['entries'], 0, info['shiny']),
                          (info['callbacks'], base+info['shiny'], base+info['end'])]:
        check(len(group) == len(set(group)) == 3 and all(lo < x < hi and x & 1 for x in group),
              'settings ABI')
    lengths = len(NARC(image.file(167)).files[51]), len(NARC(image.file(156)).files[829])
    heap, _ = update.heap_space(*lengths)
    check(heap + 6208 - 5652 + 256 - 352 >= 8192, 'settings heap')
    start, old_end = image.files[54]
    end = start + len(packed)
    # The base build shortened overlay 54 by 16 bytes. Check those bytes and
    # the following 484 bytes of padding before extending the FAT entry.
    spare = '8521cc92f7f55531f8df3cfc253377fdca0efb771af71f52cde2da4874ee6e79'
    check(old_end-start == 60376 and end <= old_end+500 and sha(image.chunk(old_end, 500)) == spare
          and all(idx == 54 or b <= start or a >= end for idx, (a, b) in enumerate(image.files)),
          '54 padding')
    word = 0x1000000 | len(packed)
    record = struct.pack('<8I', 54, base, size, 0, base+size, base+size, 54, word)
    y9 = bytearray(image.chunk(image.y9, image.y9_bytes))
    y9[54*32:55*32] = record
    module = struct.pack('<24I', 0x314d4955, 2, 0, 0, 54, 54, base, size, 0, base+size,
                         base+size, word, zlib.crc32(code), *info['entries'], zlib.crc32(packed),
                         zlib.crc32(y9), image.y9, image.y9_bytes, len(image.raw), start, end, 129)
    return [('scene54', start, packed),
            ('fat54', image.fat+54*8, struct.pack('<II', start, end)),
            ('y9-54', image.y9+54*32, record),
            ('seed', image.offset(update.MODULE, 96), module),
            ('shiny', image.offset(update.SHINY, 12), struct.pack('<3I', *info['callbacks']))]


@dataclass(frozen=True)
class Modules:
    original: tuple
    oak: bytes
    entries: dict
    settings: bytes
    info: dict
    packed: bytes
    battle: bytes
    exports: dict


def fixed(*, battle_cxx17=False):
    """Compile the shared ARM code once per set of localized builds."""
    with tempfile.TemporaryDirectory() as work:
        old = prev.assemble(work)
        oak, ptr = menu.assemble(work)
        code, info = variant.compile_scene(work, ptr['rules_text'])
    battle, exports, extra = native.build(cxx17=battle_cxx17)
    check(menu.START + len(oak) <= native.AUX and native.AUX + len(extra) <= native.LIMIT
          and native.LIMIT + 100 == menu.SCRATCH, 'auxiliary code and HP anchors')
    check(menu.TEXT == native.END + 4 and menu.TEXT_LIMIT == 0x23dd700
          and ptr['game_rules_read'] == 0x23ca601, 'layout')
    oak = oak.ljust(native.AUX - menu.START, b'\0') + extra
    return Modules(old, oak, ptr, code, info, pack_scene(code, 60876), battle, exports)


def build(data, language, charmap, *, parts=None, battle_cxx17=False):
    """Apply Challenge to a verified 1.3.7 game, checking every edit and the final digest."""
    check(parts is None or not battle_cxx17, 'cannot select a compiler for prebuilt modules')
    image = authenticated(data, language)
    if parts is None:
        parts = fixed(battle_cxx17=battle_cxx17)
    charmap = Path(charmap)
    packed, battle = scene12(image, parts.exports)
    mechanics_stages.check_ui_seeds(data)
    update.read_labels(image, '1.3.7')
    check(reservation.check(image) == 1467, 'variable conflict')
    reserved = menu.TEXT_LIMIT - native.BASE
    check(image.arm(native.BASE, reserved) == bytes(reserved), 'reserved battle/text region')
    old, entries = parts.original
    check(image.arm(prev.START, len(old)) == old and
          image.arm(prev.CALLBACK, 4) == struct.pack('<I', entries['game_rules_main']), 'base menu')
    prev_text = prev.pack_text(image, language, charmap)
    check(image.arm(prev.TEXT, len(prev_text)) == prev_text, 'base labels')
    bank = menu.pack_text(image, language, charmap)
    check(len(bank) <= menu.TEXT_CAPACITY, 'text capacity')
    arm = [
        ('oak', menu.START, parts.oak.ljust(menu.SCRATCH - menu.START, b'\0')),
        ('label', menu.TEXT, bank),
        ('entry', menu.CALLBACK, struct.pack('<I', parts.entries['game_rules_main'])),
        ('stats', native.BASE, parts.battle),
    ]
    changes = [(tag, image.offset(addr, len(value)), value) for tag, addr, value in arm]
    changes.append(('battle', image.files[12][0], packed))
    changes += scene54(image, parts.settings, parts.info, parts.packed)
    changes = menu_patch.ordered(data, changes)
    out = menu_patch.apply(data, changes)
    menu_patch.readback(data, out, changes)
    reverse = [(tag, p, image.chunk(p, len(v))) for tag, p, v in changes]
    check(menu_patch.apply(out, reverse) == data, 'byte reverse')

    result = Image(out)
    check(out[:0x200] == data[:0x200] and result.overlay(12) == battle and
          result.overlay(54) == parts.settings, 'image')
    check(result.arm(native.END, 4) == bytes(4) and result.arm(native.LIMIT, 100) == bytes(100),
          'initial battle state')
    for addr, length in [(menu.TEXT_LIMIT, 0x1400), (menu.SCRATCH, 20)]:
        check(result.arm(addr, length) == image.arm(addr, length), 'bag and Oak state')
    targets = parts.exports | iv.ENTRIES
    for where, _, key in (*HOOKS, *iv.BATTLE):
        k = where - iv.SCENE
        check(_branch(where, battle[k:k+4]) == (targets[key] & ~1), 'call ' + key)
    check(reservation.check(result) == 1467, 'variable post')
    update.read_labels(result, '1.3.7')
    mechanics_stages.check_ui_seeds(out)
    from .settings import geometry
    layout = geometry.check(result)
    check(layout['plans'] == geometry.PLANS and layout['peak'] <= 352, 'settings layout')
    check(sha(out) == TARGETS[language], 'Challenge output mismatch for ' + language)
    return out
