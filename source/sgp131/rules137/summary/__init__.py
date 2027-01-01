"""Install the three Summary pages without changing the native viewer or Oak."""
from pathlib import Path
from struct import pack, unpack_from
from tempfile import TemporaryDirectory
import zlib

from ndspy.narc import NARC
from localization import summary_labels as labels
from sgp12.rom import bl_thumb, sha
from sgp131 import ui_compile, ui_verify, menu_patch
from sgp131.rules137 import first
from sgp131.rules137.first import first_palette

HERE = Path(__file__).resolve().parent
LOAD = ui_compile.SOURCE / 'features/options/tools/carica_text.py'
NATIVE = ui_compile.SOURCE / 'native-guide'
TIPS = HERE / 'tips.py'

# Keep the old 80-byte Thumb trampolines, Oak callbacks and EV/IV text wrapper
# in place. The only approved edits between HOST and PAINT after HOOK are BLs.
HOST, HOOK, TAIL = 0x01ff8880, 0x01ff91f4, 0x01ff9244
LABELS, PAINT, STYLE = 0x01ff9348, 0x01ff93a8, 0x01ff9958
CHECKS, TEXT, STATE = 0x01ff9b20, 0x01ff9b70, 0x01ff9fc0

WIDTH_SHA = '9056ed8029423336c0c7d7cf88c8e04841f09849bf431ce6d1c6ebebd4358e84'
BANK = {
    'IT': '4f22e92e1f78d031b863673f6e76873cb48af38828ca7090f9964ad5e6f0e67e',
    'EN': '21ff0689b3ad78b0ef99ec36ab76e95e14678df70801b0eb97e984b38923ed69',
    'ES': 'c3cd30d3127baea6603cf52d742809fe27436f6ef215e5ea1fbed6340af9b576',
    'FR': '5abd2e465bfb8b8ff27c694c9190bb4970234d9c14b282d0b7c2c954582db73b',
    'DE': '91c23a30ba85ac1edd3fba2aa74f84eda33b0ba9cf4b01a223fe0b977fd279bc',
}
MOD = (
    (HOST, HOOK, 2348, 'b9a4244849eb037ee5a64984c752be97a122f602325d0f6d434758a49b870d7a'),
    (PAINT, STYLE, 1296, 'e20d1f0f0a22f2f426defcd6ed3696d904869997b2ec0eab15d62cefcb4502df'),
    (STYLE, CHECKS, 324, 'b8c56ba1e58885e5e3dacac90ef5c1bb78009ddce49c76d6f2bc78552316274a'),
)
SOURCES = {
    LOAD: '45f8850662d9f748c306b15bb12d0e8d0f9598722e87debb70ee3efe6fdd32ee',
    NATIVE / 'lease.c': '46a24add1d2d845d05463ab27f7ad5862be57701c155336cae3d7ea830af331f',
    NATIVE / 'guide_present.c': '139ad0f435b67ceb33e3e537bb4f06a6f692c7354278da59fa11751ad3d6f6a6',
    NATIVE / 'summary_guide.c': 'f8173d8af623fc20de859361e61706e7a30d53759c1c9875d83d17b2143fc13d',
    TIPS: 'de1ac03632d5d11bf216afa458244e0a1daf39615bc9289a3e1c94cd46cfc4b5',
}

TARGETS = {
    'EN': '2570350f4b73fade5b84096bc93a3ae8afbc8b5080624a2da4aa57eae9a93de3',
    'IT': '0bc93365709553b9b8bc926dbb138ac537053ea096319aa66fbd993689213814',
    'FR': '18b67b007d3ed212deee7eb483b06cac79a739639f461d9772e1868b09e65b46',
    'ES': 'bcbd81713b2c4018035098157d65799c95f7d88816c64f14769907d516de475c',
    'DE': 'b518735c527b3094d138a65aa4231209a63f5fe28d884893fbf79ad7ecd7f442',
}


def need(value, message):
    if not value:
        raise ValueError('Summary Guide: ' + message)


def _compile(name, address, entries, definitions):
    with TemporaryDirectory() as work:
        tmp = Path(work).resolve()
        cc, _ = ui_compile._toolchain(tmp, successor=True)
        src = tmp / 'guide.c'
        obj = tmp / 'guide.o'
        # All three translation units share the original heap, native Window
        # and input ABI. Each uses only the helpers it needs.
        src.write_text(definitions + '''
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wunused-function"
#include "lease.c"
#include "guide_present.c"
#pragma clang diagnostic pop
''' + (HERE / name).read_text())
        ui_compile._run([cc, *ui_compile.FLAGS, '-I', str(NATIVE),
                         '-c', str(src), '-o', str(obj)],
                        tmp, {'guide.c', 'guide.o', 'guide.su'})
        loader = ui_compile.module(LOAD, 'loader_summary_guide')
        code, symbols = loader.load_text(obj.read_bytes(), address, entries)
        return code, {key: symbols[key] for key in entries}


def assemble():
    body, entries = _compile('host.c', HOST, ('guide_main', 'guide_cleanup'),
                             f'''#define GUIDE_COPY_DECL static __attribute__((noinline))
#define GUIDE_STYLE {STYLE+1}u
#define GUIDE_DRAW {PAINT+1}u
''')
    paint, p = _compile('summary_draw.c', PAINT, ('summary_draw',),
                        f'#define GUIDE_TEXT_ADDRESS {TEXT}u\n')
    frame, f = _compile('frame.c', STYLE, ('read_style',), f'#define CHECKS {CHECKS}u\n')
    return body, entries, paint, p['summary_draw'], frame, f['read_style']


def bank(language, charmap, widths):
    need(sha(widths) == WIDTH_SHA and sha(TIPS.read_bytes()) == SOURCES[TIPS], 'text inputs')
    tips = ui_compile.module(TIPS, 'summary_tips')
    data = tips.pack(language, Path(charmap), widths)
    need(tips.TEXT == TEXT and len(data) == STATE - TEXT and sha(data) == BANK[language], 'text')
    return data


def modules():
    for path, pin in SOURCES.items():
        need(sha(path.read_bytes()) == pin, 'source ' + path.name)
    body, entries, paint, p, frame, f = assemble()
    need(entries == {'guide_main': HOST + 1, 'guide_cleanup': 0x01ff8f09}
         and p == PAINT + 1 and f == STYLE + 1, 'Thumb entry points')
    for blob, (start, end, size, pin) in zip((body, paint, frame), MOD, strict=True):
        need(len(blob) == size <= end - start and sha(blob) == pin, 'code at ' + hex(start))
    extra = paint.ljust(STYLE - PAINT, b'\0') + frame.ljust(CHECKS - STYLE, b'\0')
    return body.ljust(HOOK - HOST, b'\0'), entries, extra


def frames(files):
    """Match the native graphics and palettes to the 20 prepacked 608-byte reads."""
    need(len(files) == 52, 'NARC 38 count')
    member = files[51]
    need(len(member) >= 48448 and member[:4] == b'UIR2'
         and unpack_from('<5I', member, 20) == (20, 128, 608, 576, 32), 'resource directory')
    checks = []
    for i in range(20):
        tile, palette = files[i + 2], files[i + 26]
        need(len(tile) == 640 and tile[:4] == b'RGCN'
             and len(palette) == 552 and palette[:4] == b'RLCN', 'native frame geometry')
        raw = bytes(tile[48:624]) + bytes(palette[40:72])
        at = 128 + 608 * i
        need(member[at:at + 608] == raw, 'frame or palette ' + str(i))
        checks.append(zlib.crc32(raw))
    need(sha(member[128:48448]) ==
         '96490ff4d596a9c21f4a8d8ac7a42a4c7c57834bbfbcd8a7ef0b2a0aed14e102', 'resources')
    return pack('<20I', *checks)


def unchanged(image, language):
    palette = pack('<31Hxx', *sum(first_palette.THEMES, ()), *first_palette.COLORS)
    need(image.arm(STATE, 64) == bytes(64) and image.arm(0x023d7ac0, 64) == palette
         and sha(image.arm(TAIL, LABELS - TAIL)) ==
         'd88e447225e5085797968953d1c018d4e24de3381ce483f7bbfa90dc9d2d127a', 'state, ramp or Oak')
    wrapper = image.arm(LABELS, PAINT - LABELS)
    if language == 'DE':
        need(wrapper[40:56] == labels.LABELS_REPLACEMENT, 'German labels')
        wrapper = wrapper[:40] + labels.LABELS_PREIMAGE + wrapper[56:]
    need(sha(wrapper) == labels.WRAPPER_SHA256, 'label wrapper')


def hooks(original, entries):
    """Retain the prologues, return paths and native addresses of both trampolines."""
    need(len(original) == TAIL - HOOK == 80, 'hook size')
    changed = bytearray(original)
    for offset, symbol in ((12, 'guide_main'), (62, 'guide_cleanup')):
        site = HOOK + offset
        target = ui_verify._branch(site, original[offset:offset + 4])
        need(HOST <= target < HOOK, 'old Summary BL')
        new = entries[symbol]
        need(HOST < new < HOOK and new & 1, 'new Thumb address')
        changed[offset:offset + 4] = bl_thumb(site, new)
        need(ui_verify._branch(site, changed[offset:offset + 4]) == new - 1, 'new Summary BL')
    return bytes(changed)


def payload(image, language, charmap):
    first._check_oak(image, native=True)
    unchanged(image, language)
    need(sha(image.arm(0x01ff8a1a, 96)) ==
         'e9c85f702347a58698951876d43662f5f6690f5dbff0290465a435892e46bf08', 'automatic badge')
    fonts = NARC(image.file(145)).files
    need(fonts and len(fonts[0]) == 33101 and sha(fonts[0]) ==
         '9a17de3036f4aac8540163e560a60d83b7facde78d0ec41e688374fdbf669e73', 'font 0')
    data = bank(language, charmap, fonts[0][0x7f50:])
    checks = frames(NARC(image.file(167)).files)
    host, entries, extra = modules()
    orig = image.arm(HOOK, 80)
    patched = hooks(orig, entries)
    edits = [(HOST, host)]
    for i in (12, 62):
        if orig[i:i + 4] != patched[i:i + 4]:
            edits.append((HOOK + i, patched[i:i + 4]))
    edits.append((PAINT, extra + checks + data))
    need(len(host) == HOOK - HOST and PAINT + len(edits[-1][1]) == STATE, 'boundaries')
    return edits


def apply(data, language, charmap):
    need(language in first.TARGETS and sha(data) == first.TARGETS[language], 'first setup image')
    image = ui_verify.Image(data)
    plan = payload(image, language, charmap)
    changes = menu_patch.ordered(data, [(f'summary-{a:x}', image.offset(a, len(b)), b) for a, b in plan])
    result = menu_patch.apply(data, changes)
    menu_patch.readback(data, result, changes)
    after = ui_verify.Image(result)
    unchanged(after, language)
    need(all(after.arm(a, len(b)) == b for a, b in plan), 'readback')
    need(sha(result) == TARGETS[language], 'final image for ' + language)
    return result
