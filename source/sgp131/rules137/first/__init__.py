"""Install a single first-run controller after the complete Options stage."""
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
from ndspy import codeCompression
from ndspy.narc import NARC

from sgp12.blz import blz_decomprimi, ndspy_decomprimi_sicuro
from sgp12.rom import bl_thumb, sha
from sgp131 import menu_patch, ui_compile, ui_verify
from . import first_palette, first_text

HERE = Path(__file__).resolve().parent
SOURCES = ui_compile.SOURCE / 'features/options/sorgenti'
BASE, LIMIT = 0x023D9000, 0xEC0
EXTRA, EXTRA_LIMIT = 0x023CA800, 1536
HELP, HELP_LIMIT = 0x023D3800, 1536
WORDS, SIZE = 0x023D7500, 1536
TEMPLATES = 0x023D9F40
OAK = 0x02106068
OAK_GUIDE = (0x01FF9245, 0x01FF9285, 0x01FF930D)
OAK_NATIVE = (0x021E5901, 0x021E5995, 0x021E5B49)
NEW_FIELD, CONTINUE_FIELD = 0x020FA15C, 0x020FA16C
MENU = (36, 0x021E5900, 864, 0, 0x021E5C44, 0x021E5C48, 36, 0x01000000 | 792)
CODE_SHA = 'e483111dc7a478106ecaca27dab0c4641ac759ed58f1db38a096f7db7c8f8758'
EXTRA_SHA = '8dbf9712f9aa3387613505406d6b6c68f32dfe9c6cda92ed861c6e24556f310c'
TARGETS = {
    'EN': '594ae5945026d7eb48610630baf969c9d9049d3fedbbee4b6a927ec09630e508',
    'IT': 'b4eaaeec9971821a779cd9ef27d57a9d3d1a0f459f47202c6bbd8544a34f36d5',
    'FR': '803c3daddfcff50eb00f7f90c1ec4d9e32604597478b525557b4e3e7b92992fc',
    'ES': '8c5c1dfabbe0f96dd628275e0e3fd309239abd5a4c85f808bc82f20bb9ebf15f',
    'DE': 'f7bd93fc0b53bc19467dc537c8206a1e926550d251a65d3a09f2c15697e982df',
}
ENTRIES = tuple('sgp_' + name + '_' + step
                for name in ('cont', 'new') for step in ('init', 'main', 'exit'))


def require(ok, message):
    if not ok:
        raise ValueError('First setup: ' + message)


def unit():
    """Keep the original heap, fade, skip guard and Continue exit."""
    original = (SOURCES / 'continua_domanda.c').read_text()
    markers = tuple('__attribute__((used, noinline, section(".text")))\nstatic ' + stmt
                    for stmt in ('void cont_disegna(', 'u32 cont_init(', 'u32 cont_main(',
                                 'u32 cont_exit('))
    require(all(original.count(m) == 1 for m in markers), 'legacy controller')
    first, init, main, exit_ = (original.index(m) for m in markers)
    require(first < init < main < exit_, 'legacy layout')
    return (original[:first] + '#include "first.c"\n' +
            original[init:main] + original[exit_:])


def _link(source_text, base, entries):
    with TemporaryDirectory() as work:
        tmp = Path(work).resolve()
        compiler, _ = ui_compile._toolchain(tmp, successor=True)
        obj = tmp / 'sheet.o'
        source = tmp / 'sheet.c'
        source.write_text(source_text)
        ui_compile._run([compiler, *ui_compile.FLAGS,
                         '-DSGP_UI_RIS_ADDR=0x023D9EC0u', '-DSGP_UI_STATO_ADDR=0x023D9F60u',
                         '-I', str(HERE), '-I', str(SOURCES), '-c', str(source), '-o', str(obj)],
                        tmp, {source.name, obj.name, 'sheet.su'})
        loader = ui_compile.module(SOURCES.parent / 'tools/carica_text.py', 'loader_first')
        code, symbols = loader.load_text(obj.read_bytes(), base, entries)
    return code, {key: symbols[key] for key in entries}


def _extra():
    preamble, sep, _ = unit().partition('static u32 cont_deve_chiedere(void)')
    require(sep, 'first-run preamble')
    # Verify the actual ARM ABI of the previous owner. The field loader
    # clears sizeof(TrainingState), including its final shiny_admitted word.
    checks = ('#include "../../training-native/state.h"\n'
              '_Static_assert(sizeof(TrainingState)==1056, "training state");\n'
              '_Static_assert(__builtin_offsetof(TrainingState,shiny_admitted)==1052, "tail");\n')
    return _link(preamble + checks + '#include "first_extra.c"\n', EXTRA, ('first_extra',))


def measure():
    """Measure both isolated objects without constructing a cartridge image."""
    sheet, _ = _link(unit(), BASE, ENTRIES)
    extra, symbols = _extra()
    return dict(sheet=len(sheet), extra=len(extra), sheet_sha=sha(sheet), extra_sha=sha(extra),
                entry=hex(symbols['first_extra']))


def assemble():
    code, symbols = _link(unit(), BASE, ENTRIES)
    require(0 < len(code) <= LIMIT, f'code size {len(code)}')
    require(sha(code) == CODE_SHA, 'linked Thumb code')
    return code, symbols


def assemble_extra():
    extra, symbols = _extra()
    require(0 < len(extra) <= EXTRA_LIMIT and symbols['first_extra'] == EXTRA+1,
            f'lower display entry or size {len(extra)}')
    require(sha(extra) == EXTRA_SHA, 'linked lower display code')
    return extra


def payload(code, symbols, text, extra, help_text):
    require(0 < len(code) <= LIMIT and len(code) % 2 == 0, 'code')
    require(set(symbols) == set(ENTRIES) and
            all(v & 1 and BASE < v < BASE + len(code) for v in symbols.values()), 'callbacks')
    require(len(text) == SIZE and text[-64:] == bytes(64), 'text/palette boundary')
    require(0 < len(extra) <= EXTRA_LIMIT and sha(extra) == EXTRA_SHA, 'lower display code')
    require(len(help_text) == HELP_LIMIT, 'help bank')
    palette = pack('<31Hxx', *sum(first_palette.THEMES, ()), *first_palette.COLORS)
    callbacks = b''.join(pack('<3Ii', *(symbols[k] for k in ENTRIES[i:i+3]), -1)
                         for i in (0, 3))
    # Restore just the three native callbacks. The overlay id (53), the
    # Summary host and all shared Guide code and resources stay intact.
    return ((OAK, pack('<3I', *OAK_NATIVE)),
            (EXTRA, extra.ljust(EXTRA_LIMIT, b'\0')), (HELP, help_text),
            (WORDS, text[:-64] + palette), (BASE, code.ljust(LIMIT, b'\0')),
            (TEMPLATES, callbacks))


def check_room(image):
    require(sha(image.arm(0x0201AD0C, 0x4D8)) ==
            '015de400261c6e6b0a2d7e8bfc12a95129a745780e52e572dd1df6fa89de8508' and
            sha(image.arm(0x0200E320, 120)) ==
            '06895588b3b12c0d5a7d333b6325e03b2726644238d3ce6cdbc3ff58f6629658',
            'hidden layer or native VBlank queue')
    # Replacing the New Game template at +20 also retires the Oak editor.
    # Its two live exports (rules read and Options labels) precede EXTRA.
    # The battle routines begin exactly at the exclusive end of the slot.
    require(EXTRA + EXTRA_LIMIT == 0x023CAE00 and
            image.arm(TEMPLATES+20, 4) == pack('<I', 0x023CA9FD) and
            sha(image.arm(0x023CA600, 2048)) ==
            'c15fbd46d7c560d7e6fdc898eb761350557c105300bc6e61c48873f4f37d46c2' and
            image.overlay(54).count(pack('<I', 0x023CA75D)) == 1 and
            sha(image.arm(0x023CAE00, 0x268)) ==
            '06cef576a69fc8b08dc04d45128a0ab75d2dbe3c111ea04ee1ccefabf0888cf2',
            'New Game, Options or battle code')
    # The text is immutable and installed at autoload. Leave a gap of
    # 992 bytes after the checked runtime and 512 before the field guide.
    require(0x023D3000 + 1056 + 992 == HELP and HELP + HELP_LIMIT + 512 == 0x023D4000 and
            image.arm(0x023D3000, 4096) == bytes(4096) and
            sha(image.arm(0x023D0100, 11776)) ==
            'd4020a0c4f4d4ebd9619b9fe8799934af93539b4c5b013a47401e01e2601d955' and
            sha(image.arm(0x023D6800, 1536)) ==
            'dd22cdcacd0e6cb12c7aa9530ddbb39b982a490c981d6309802b3d8ade5f9fcf',
            'training runtime and reserved tail')


def _redirect(overlay):
    """New Game goes through setup exactly once. Continue is independent."""
    require(len(overlay) == MENU[2], 'menu size')
    revised = bytearray(overlay)
    for site, old, new in ((0x021E5944, OAK, TEMPLATES+16),
                           (0x021E5998, TEMPLATES+16, NEW_FIELD),
                           (0x021E5A34, TEMPLATES, TEMPLATES)):
        offset = site - MENU[1]
        require(overlay[offset:offset+4] == pack('<I', old), 'menu successor')
        revised[offset:offset+4] = pack('<I', new)
    return bytes(revised)


def _check_oak(image, *, native):
    callbacks = OAK_NATIVE if native else OAK_GUIDE
    require(image.arm(OAK, 16) == pack('<4I', *callbacks, 53) and
            image.arm(0x02088424, 8) == pack('<HHI', 0x4B00, 0x4718, 0x01FF91F5) and
            image.arm(0x0208856C, 8) == pack('<HHI', 0x4B00, 0x4718, 0x01FF9229) and
            sha(image.arm(0x01FF91F4, 80)) ==
            '33fc20acbb2f33766702b93355cdb58b5d7c4c2871ad21ba5fb7c64d71613841',
            'Oak template or Summary Guide')


def route(image):
    """Install the sheet after Save_InitDynamicRegion and before Oak.

    Oak and its naming screen borrow the same Options block. The post-Oak initializer sets
    trainer details and starts the clock without reinitializing the save.
    """
    require(image.records[36] == MENU and
            sha(image.file(36)) == 'b3ab56b5508ae506de9a217341bf643bd3dd673d2ef13985f3003e691c6393d6',
            'menu overlay record or stream')
    original = image.overlay(36)
    require(sha(original) == '0592773d09be4bc664e3765d1add023eb6c4c641291ba7b3d53730cca68d8d0b',
            'menu overlay body')
    _check_oak(image, native=False)
    require(sha(image.arm(0x01FF9244, 0x104)) ==
            'd88e447225e5085797968953d1c018d4e24de3381ce483f7bbfa90dc9d2d127a' and
            sha(image.overlay(53)) ==
            '19a3c683b5e82e37d71bb3cab902b106c14694676550482c15fcdf6c4a850ac0' and
            sha(image.arm(NEW_FIELD, 32)) ==
            'd3e6db7ab4ddb066de5a8b9b28bdddd31862bc5cd0539e24989ee639fd4a1830',
            'Oak, Guide or field templates')
    revised = _redirect(original)
    packed = codeCompression.compress(revised)
    require(len(packed) == len(image.file(36)) and
            sha(packed) == '9b41d2e94a22ef33241630d79ed3d6657cd2d51de2b9e4adf7894cc04494dbd7' and
            blz_decomprimi(packed, MENU[2]) == ndspy_decomprimi_sicuro(packed, MENU[2]) == revised,
            'menu compression or layout')
    return packed


def apply(data, language, charmap):
    from .. import options_hg
    require(language in options_hg.TARGETS and sha(data) == options_hg.TARGETS[language],
            'expected complete Options stage')
    image = ui_verify.Image(data)
    menu = route(image)
    # Overlay 54 no longer enters the legacy Options controller. Its retired
    # navigation and context slots can now hold the first-setup text bank.
    require(image.arm(0x020FA354, 16) == pack('<3Ii', 0x023CD015, 0x023CD339, 0x023CD921, -1)
            and image.overlay(54)[0xf20:0xf24] != bl_thumb(0x021E6820, 0x023D75E0),
            'Options entry')
    require(sha(NARC(image.file(167)).files[51][44896:44896+3552]) ==
            'c0af1b047d21fa879f58f8ecc7db324b3d3f1a5125720a5e33876dadac3633da',
            'lower-screen map, tiles and palette')
    require(sha(image.arm(BASE, LIMIT)) ==
            '273c30f7d4d7620ae62c18385828f6508aa008b8cd01fd3064b2972c4f6260f1' and
            sha(image.arm(BASE+LIMIT, 320)) ==
            'c85b13e627888fc5c43d72c614cbfac00496cd6287485d66cb3550bed475f7bd',
            'legacy code, template or scratch preimage')
    require(sha(image.arm(WORDS, SIZE)) ==
            ('24673363e7c0bff6ab3e4dd07b3563418f5655d720cb6b13f466cb5c288c1470' if language == 'IT'
             else '59b929f41244b88cfdfe940e3f31b4b1d4085f0053b22345a49f43d5035b0835'),
            'retired navigation preimage')
    from . import first_help
    check_room(image)
    require(first_help.TEXT == HELP and first_help.TEXT_SIZE == HELP_LIMIT, 'help address')
    plan = payload(*assemble(), first_text.pack_text(image, language, Path(charmap)),
                   assemble_extra(), first_help.pack_text(image, language, Path(charmap)))
    edits = [(f'first-{a:x}', image.offset(a, len(b)), b) for a, b in plan]
    edits.append(('first-menu', image.files[36][0], menu))
    changes = menu_patch.ordered(data, edits)
    result = menu_patch.apply(data, changes)
    menu_patch.readback(data, result, changes)
    result_image = ui_verify.Image(result)
    _check_oak(result_image, native=True)
    require(all(result_image.arm(a, len(b)) == b for a, b in plan) and
            result_image.overlay(36) == _redirect(image.overlay(36)), 'readback')
    require(sha(result) == TARGETS[language], 'final image for ' + language)
    return result
