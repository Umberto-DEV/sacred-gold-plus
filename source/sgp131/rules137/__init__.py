"""Install the optional 1.3.7 rules on an authenticated 1.3.6 game."""
import struct
import tempfile
import zlib

from ndspy import _common
from ndspy.narc import NARC
from sgp12.rom import sha
from sgp12.blz import blz_comprimi_ottimo, blz_decomprimi, ndspy_decomprimi_sicuro
from sgp131 import guide_content, mechanics_stages, menu_patch, release_134, release_136, shiny_pending, update
from sgp131.ui_compile import require
from sgp131.ui_verify import Image
from . import movement, reservation
from .menu import rule_menu as oak
from .mn import field_machines as field
from .regole import runtime
from .settings import geometry, pace, variant
from .volo import fly


SCENE_SHA = '2a7b20d14c50708f22c4e20ecde38e35269c4a0b5f6dfc35876623471335e0a6'
SCENE_ROLES = ((13665, 19069, 20129), (35605729, 35606609, 35606921))
COMMON = {'title', 'continue', 'plus-settings-version', 'plus-settings-member-crc',
          'alakazam-cry', 'mira-rockets', 'mira-height', 'mira-branch'}


def assemble():
    with tempfile.TemporaryDirectory() as work:
        menu = oak.assemble(work)
        require(sha(menu[0]) == 'c1cdd839b9939b6783e6d901a6da3422c676be6dd67b386d2e3f3fa433ea6c13',
                'New Game module')
        return dict(menu=menu, rules=runtime.assemble(work), mn=field.assemble(work),
                    fly=fly.assemble(work), movement=movement.assemble(work),
                    scene=variant.compile_scene(work,menu[1]['rules_text']))


def check_scene(code, rec):
    shiny, end = rec['shiny'], rec['end']
    require(sha(code) == rec['digest'] == SCENE_SHA and rec['size'] == len(code) <= 65536
            and 0 < shiny < end and not shiny % 4 and len(code) == (end+3) & ~3
            and not any(code[end:]), 'scene identity or layout')
    for points, lo, hi in ((rec['entries'], 0, shiny),
                           (rec['callbacks'], update.ADDRESS+shiny, update.ADDRESS+end)):
        require(len(points) == len(set(points)) == 3 and
                all(x & 1 and lo < x < hi for x in points), 'scene entry points')
    require((tuple(rec['entries']), tuple(rec['callbacks'])) == SCENE_ROLES,
            'scene callback order')


def check_module(readback, expected):
    require(len(expected) == 96 and readback == expected, 'scene module readback')


def pack_scene(code, capacity):
    """Keep the original file extent. A larger ROM changes the DS header and cheat IDs."""
    packed = blz_comprimi_ottimo(code)
    require(0 < len(packed) <= capacity and len(packed) < len(code) <= 65536
            and not len(packed) % 4, 'settings compressed capacity')
    require(blz_decomprimi(packed, len(code)) == ndspy_decomprimi_sicuro(packed, len(code)) == code,
            'settings compression roundtrip')
    return packed


def install_scene(raw,scene):
    code,rec=scene
    image=Image(raw)
    check_scene(code,rec)
    require(sha(image.overlay(54))==update.PAYLOAD,'scene preimage')
    lengths=len(NARC(image.file(167)).files[51]),len(NARC(image.file(156)).files[829])
    heap,guide=update.heap_space(*lengths)
    heap += 6208 - 5652 + 256 - 352
    require(heap>=8192,'settings heap')
    start,old_end=image.files[54]
    packed=pack_scene(code,old_end-start)
    data=bytearray(raw)
    end=start+len(packed)
    data[start:end]=packed
    struct.pack_into('<II',data,image.fat+54*8,start,end)
    base,size=update.ADDRESS,len(code)
    word=0x1000000|len(packed)
    struct.pack_into('<8I',data,image.y9+54*32,54,base,size,0,base+size,base+size,54,word)
    y9=data[image.y9:image.y9+image.y9_bytes]
    module=struct.pack('<24I',
                     0x314d4955,2,0,0,54,54,base,size,0,base+size,base+size,word,
                     zlib.crc32(code),*rec['entries'],zlib.crc32(packed),zlib.crc32(y9),
                     image.y9,image.y9_bytes,len(data),start,end,129)
    start_module=image.offset(update.MODULE,96)
    data[start_module:start_module+96]=module
    struct.pack_into('<3I',data,image.offset(update.SHINY,12),*rec['callbacks'])
    out=bytes(data)
    installed=Image(out)
    check_module(installed.arm(update.MODULE,96),module)
    require(installed.overlay(54)==code and installed.file(54)==packed and
            struct.unpack('<3I',installed.arm(update.SHINY,12))==tuple(rec['callbacks']),'scene readback')
    mechanics_stages.check_ui_seeds(out)
    require(struct.unpack_from('<H',out,0x15e)[0] == _common.crc16(out[:0x15e]),'header CRC')
    require(installed.records[54] == (54,base,size,0,base+size,base+size,54,word), 'scene directory')
    return out


def compose(before, language, common_edits, *, charmap):
    release_134._authenticate(before, language, '1.3.6')
    require(sha(charmap.read_bytes()) == guide_content.CHARMAP_SHA256, 'charmap')
    changes = list(common_edits)
    require(len(changes) == len(COMMON) and {e[0] for e in changes} == COMMON, 'shared edit set')
    image = Image(before)
    release_136.check_menus(image, language)
    shiny_pending.verify(image)
    require(reservation.check(image) == 1467, 'rules variable inputs')
    parts = assemble()
    changes += runtime.edits(image, parts['rules'])
    changes += oak.edits(image, language, parts['menu'], charmap)
    changes += field.edits(image, language, parts['mn'], charmap)
    changes += fly.edits(image, language, parts['fly'], charmap)
    strings = pace.labels(image, language, charmap)
    changes += movement.edits(image, language, parts['movement'], strings)
    changes = release_136.finalize(image, changes)
    interim = menu_patch.apply(before, changes)
    menu_patch.readback(before, interim, changes)
    release_136.check_menus(Image(interim), language)
    out = install_scene(interim, parts['scene'])
    result = Image(out)
    layout = geometry.check(result)
    require(layout['plans'] == 35604 and layout['peak'] <= 352, 'settings layout')
    require(reservation.check(result) == 1467, 'rules variable outputs')
    require(sha(NARC(result.file(141)).files[260]) == reservation.MIRA, 'Route 47')
    runtime.verify(result, parts['rules'])
    require(result.arm(0x020825A6, 2) == image.arm(0x020825A6, 2), 'native HM predicate')
    movement.verify(result, language, parts['movement'], strings)
    movement.check_owner(image, result, parts['movement'], strings)
    reverse = []
    for name, pos, data in changes:
        if name != 'menu-y9-crc':
            require(out[pos:pos+len(data)] == data, 'readback '+name)
        reverse.append((name, pos, before[pos:pos+len(data)]))
    require(menu_patch.apply(interim, reverse) == before, 'reverse')
    start = shiny_pending.NATIVE
    base = image.offset(start, 8192)
    restored = bytearray(result.arm(start, 8192))
    for _, pos, original in reverse:
        if pos < base+8192 and pos+len(original) > base:
            require(base <= pos and pos+len(original) <= base+8192-32, 'cross-owner')
            restored[pos-base:pos-base+len(original)] = original
    require(sha(restored) == oak.SHINY_SHA and restored[-32:] == shiny_pending.CODE and
            result.arm(shiny_pending.DELETE, 32) == image.arm(shiny_pending.DELETE, 32), 'shiny.pending')
    return out
