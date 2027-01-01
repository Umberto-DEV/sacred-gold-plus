"""Small synthetic cartridge for the successor. No game, toolchain or save."""
from contextlib import contextmanager, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from zlib import crc32

from ndspy import codeCompression, fnt
from ndspy.narc import NARC
from distribution.release_series import R1
from sgp12.rom import bl_thumb, sha
from . import guide_content, menu_patch, onboarding_version as bank, release_134, reusable_tm, ui_verify, update
from .test_ui_resource import manual_resource
from . import release_137 as release
from .rules137 import challenge, first, options_hg, summary


Y9 = 0x200
CODE = bytes(64556)
OLD = bytes.fromhex('40012201ae012401ae012701ffff')
NEW = bytes.fromhex('40012201ae012401ae012801ffff')
LANGUAGES = ('EN', 'IT', 'FR', 'ES', 'DE')
LEARN = 0x8654C
SITE = 0x865A6
TM_CALL = 0x020825B4
TM_OFFSET = TM_CALL - 0x0208254C
TM_STUB = 0x023C8F6C
PREFIX = bytes(90) + b'\x07\xd1' + bytes(12)
BEFORE = PREFIX + bl_thumb(TM_CALL, 0x02078434) + bytes(28)
AFTER = PREFIX + bl_thumb(TM_CALL, TM_STUB) + bytes(28)


def fake_rules(raw, language, common, *, charmap):
    """Only simulate the local call. The native package owns remaining edits."""
    if charmap.read_bytes() != b'font' or language not in LANGUAGES or len(common) != 8:
        raise ValueError('wrong rules handoff')
    rows = list(common) + [('rules-tm-call', LEARN+TM_OFFSET, bl_thumb(TM_CALL, TM_STUB))]
    return menu_patch.apply(raw, menu_patch.ordered(raw, rows))



def route_47(y, *, guard_rockets=False):
    """Keep the geometry of scripts 7 and 10 on otherwise synthetic bytes."""
    data = bytearray([0xA5]) * 0x8CA
    struct.pack_into('<i', data, 24, 0x8CA-28)
    struct.pack_into('<i', data, 36, 0x368-40)
    struct.pack_into('<5H', data, 0x368, 73, 1500, 96, 32, 0x3FE6)
    cry = 0x37B if guard_rockets else 0x7AA
    struct.pack_into('<HBiH', data, 0x372, 28, 0, cry-0x379, 104)
    struct.pack_into('<3H', data, 0x7A4, 219, 97, 2)
    for pos in (0x37B, 0x7AA):
        struct.pack_into('<4HB5H', data, pos, 76, 65, 0, 45, 17, 77, 50, 53, 97, 2)
    if guard_rockets:
        struct.pack_into('<3HBi', data, 0x7B0, 32, 0x3FE6, 28, 0, 0x1BF-0x7BB)
    target = 0x7B0 if guard_rockets else 0x1BF
    data += struct.pack('<4H', 685, 0x8004, 0x8005, 0x8006)
    data += struct.pack('<3H', 17, 0x8005, y)
    data += struct.pack('<HBiH', 28, 1, target-0x8DF, 2)
    return bytes(data)


ROUTE_BEFORE = route_47(0)
ROUTE_AFTER = route_47(10, guard_rockets=True)
ROUTE_SPANS = ((0x375, 0x377), (0x7B0, 0x7BB), (0x8D6, 0x8D7), (0x8DB, 0x8DD))


def cartridge(locale=1, script=ROUTE_BEFORE, scripts_id=141):
    """Exercise the real Image, NARC, label and menu readers on disposable bytes."""
    arm, fat = 0x4000, 0x1400
    start = arm + 0x111860
    resident = start + 8192 + 96
    table = resident + 98304
    raw = bytearray(table + 36)
    struct.pack_into('<4I', raw, 0x20, arm, 0, 0x02000000, len(raw)-arm)
    struct.pack_into('<9I', raw, arm+0xBA0, 0x02000000+table-arm, 0x02000000+len(raw)-arm,
                     0x02111860, 0x02111860, 0x021E5900, 0, 0, 0xDEC00621, 0x2106C0DE)
    struct.pack_into('<9I', raw, table, 0x01FF8000, 8192, 0, 0x027E0000, 96, 32, 0x023C8000, 98304, 0)
    folders = [(d, fnt.Folder(files=[name], firstID=i))
               for d, name, i in [('1', '2', scripts_id), ('2', '7', 156), ('4', '6', 175)]]
    folders.append(('3', fnt.Folder(files=list('2345678'), firstID=161)))
    directory = fnt.Folder(folders=[('0', fnt.Folder(folders=folders))])
    names = fnt.save(fnt.Folder(folders=[('a', directory)]))
    struct.pack_into('<6I', raw, 0x40, 0x3000, len(names), fat, 4104, Y9, 4128)
    raw[0x3000:0x3000+len(names)] = names
    for i in range(129):
        struct.pack_into('<8I', raw, Y9+32*i, i, 0, 0, 0, 0, 0, i, 0)

    def add(i, data):
        lo = len(raw)
        raw.extend(data)
        struct.pack_into('<II', raw, fat+8*i, lo, len(raw))
        return lo, len(raw)

    def archive(files):
        return NARC.fromFilesAndNames(files).save()

    packed = codeCompression.compress(CODE)
    extent = add(54, packed)
    row = (54, 0x021E5900, len(CODE), 0, 0x021F552C, 0x021F552C, 54, 0x01000000 | len(packed))
    struct.pack_into('<8I', raw, Y9+32*54, *row)
    scripts = NARC.fromFilesAndNames([b'abc']*260 + [script] + [b'd']*704)
    scripts.endiannessOfBeginning = '>'
    add(141, scripts.save())
    trigger = struct.pack('<8H', 7, 141, 397, 1, 1, 0, 0, 0x61A0)
    event = struct.pack('<4I', 0, 0, 0, 1) + trigger
    add(161, archive([b'']*146+[event]))
    widths = bytes([6])*509
    add(145, archive([bytes(0x7F50) + widths]))
    guide = bytes(5000)
    messages = archive([b'']*829+[guide])
    msg_extent = add(156, messages)
    settings = bytearray(manual_resource({2: struct.unpack('<7H', OLD)}))
    struct.pack_into('<I', settings, 35380+12, locale)
    struct.pack_into('<I', settings, 35380+56, crc32(widths))
    member = settings[35380:]
    add(167, settings)
    graphics = bytearray(3136)
    graphics[848:1232] = update.tiles('1.3.6')
    tilemap = bytearray(1572)
    tilemap[1446:1458] = bytes.fromhex('19701a701b701c701d701e70')
    tilemap[1510:1522] = bytes.fromhex('1f7020702170227023702470')
    add(175, archive([b'']*15+[bytes(graphics), b'', bytes(tilemap)]))
    words = [b'\xff\xff']*29
    words[20] = release_134.GAME_NAME + OLD
    raw[resident+0x12800:resident+0x12800+1008] = bank.pack(words)
    struct.pack_into('<I', raw, 0x80, len(raw))
    struct.pack_into('<24I', raw, resident+0xFB60, 0x314D4955, 2, 0, 0, 54, 54,
                     *row[1:6], row[7], crc32(CODE), 0xC771, 0xD0D1, 0xD51D, crc32(packed),
                     crc32(raw[Y9:Y9+4128]), Y9, 4128, len(raw), *extent, 129)
    struct.pack_into('<16I', raw, resident+0xFBC0, 0x32435255, 2, locale, len(settings), 468, 51,
                     35380, len(member), 48320, crc32(settings[:468]), crc32(member), crc32(widths), 509, 64, 7, 0)
    struct.pack_into('<16I', raw, resident+0xFC00, 0x31435247, 1, locale, 0, 156, *msg_extent, len(raw),
                     len(messages), len(messages)-5000, 5000, crc32(guide), 4, 467, 0, 0)
    raw[LEARN:LEARN+140] = BEFORE + struct.pack('<I', 0x654)
    return bytes(raw)


@contextmanager
def fixture(*, all_languages=False, raw=None, version='1.3.7'):
    """Provide temporary input contracts, test code identities and an admitted successor."""
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        inputs = root / 'inputs'
        inputs.mkdir()
        (root / 'charmap').write_bytes(b'font')
        targets = {}
        for i, lang in enumerate(LANGUAGES):
            if lang != 'IT' and not all_languages:
                continue
            data = cartridge(i) if raw is None else raw
            targets[lang] = dict(bytes=len(data), sha256=sha(data))
            if all_languages:
                (inputs / f'{lang}.nds').write_bytes(data)
        (root / 'game-1.3.6.json').write_text(json.dumps(dict(targets=targets)))
        with patch.object(release_134, 'DISTRIBUTION', root), \
                patch.object(guide_content, 'CHARMAP_SHA256', sha(b'font')), \
                patch.object(update, 'PAYLOAD', sha(CODE)), \
                patch.object(reusable_tm, 'PREIMAGE', sha(BEFORE)), \
                patch.object(release, 'PACE_PAYLOADS', dict.fromkeys(LANGUAGES, sha(bytes(2048)))), \
                patch.object(release, '_install_rules', side_effect=fake_rules), \
                patch.object(release, 'MIRA_PREIMAGE', sha(ROUTE_BEFORE)), \
                patch.object(release, 'MIRA_POSTIMAGE', sha(ROUTE_AFTER)), \
                patch.object(release, 'VERSION', version):
            yield root


class CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = cartridge()

    def test_pace_reservation_is_exact(self):
        image = ui_verify.Image(self.raw)
        code = b'P' * 1024
        labels = b'T' * 768
        after = bytearray(self.raw)
        at = image.offset(0x023CF100, 2048)
        after[at:at+1792] = code + labels
        with patch.object(release, 'PACE_PAYLOADS', {'IT': sha(code + labels + bytes(256))}):
            release.check_field_owner(image, ui_verify.Image(bytes(after)), 'IT')
            for pos in (-2048, -1, 0, 1023, 1024, 1791, 1792, 2047):
                wrong = bytearray(after)
                wrong[at+pos] ^= 1
                with self.subTest(pos=pos), self.assertRaises(ValueError):
                    release.check_field_owner(image, ui_verify.Image(bytes(wrong)), 'IT')
            wrong = bytearray(self.raw)
            wrong[at+3] = 1
            with self.assertRaises(ValueError):
                release.check_field_owner(ui_verify.Image(bytes(wrong)), ui_verify.Image(bytes(after)), 'IT')
            with self.assertRaises(ValueError):
                release.check_field_owner(image, ui_verify.Image(bytes(after)), 'EN')

    def test_authenticate_before_any_edits(self):
        for language, reason in [('IT', '1.3.6 ROM identity'), ('XX', 'language')]:
            with self.subTest(language=language), self.assertRaisesRegex(ValueError, reason):
                release.compose_base(b'', language, charmap=Path('unused'))
        with fixture(raw=self.raw) as root:
            for wrong in (self.raw[:-1], self.raw[:-1]+b'X'):
                with self.assertRaisesRegex(ValueError, 'ROM identity'):
                    release.compose_base(wrong, 'IT', charmap=root/'charmap')

    def test_unadmitted_successor_fails_closed(self):
        for version in (None, '1.3.8'):
            with fixture(raw=self.raw, version=version) as root, \
                    self.assertRaisesRegex(ValueError, 'admitted'):
                release.compose_base(self.raw, 'IT', charmap=root/'charmap')

    def test_release_tracks_the_direct_successor_of_136(self):
        with fixture(raw=self.raw, version=release.VERSION) as root:
            if ('1.3.6', '1.3.7') in zip(R1, R1[1:]):
                result = release.compose_base(self.raw, 'IT', charmap=root/'charmap')
                self.assertEqual(result[LEARN:LEARN+136], AFTER)
            else:
                with self.assertRaisesRegex(ValueError, 'admitted'):
                    release.compose_base(self.raw, 'IT', charmap=root/'charmap')

    def test_check_full_routine_and_literal_even_with_matching_input_pin(self):
        for pos in (LEARN, SITE, SITE+1, LEARN+135, LEARN+136, LEARN+139):
            broken = bytearray(self.raw)
            broken[pos] ^= 1
            with self.subTest(pos=pos), fixture(raw=broken) as root, self.assertRaisesRegex(ValueError, 'preimage'):
                release.compose_base(bytes(broken), 'IT', charmap=root/'charmap')

    def test_preserve_high_flag_dispatch_and_native_region(self):
        from sgp13 import event_flags as hf
        before=ui_verify.Image(self.raw)
        for site in (hf.GETTER,hf.VAR_GET,hf.SET_VAR,hf.LOAD,hf.BASE,hf.BASE+hf.SIZE-1):
            wrong=bytearray(self.raw)
            wrong[before.offset(site,1)] ^= 1
            with self.subTest(site=hex(site)), self.assertRaisesRegex(ValueError,'HF02'):
                release.check_dispatch(before,ui_verify.Image(bytes(wrong)))

    def test_require_the_conditional_call_and_preserve_the_hm_branch(self):
        for pos, block in ((LEARN+TM_OFFSET, BEFORE[TM_OFFSET:TM_OFFSET+4]),
                           (SITE,b'\x07\xe0'), (LEARN+TM_OFFSET,bl_thumb(TM_CALL,TM_STUB+2))):
            def wrong(*args, **kw):
                result = bytearray(fake_rules(*args, **kw))
                result[pos:pos+len(block)] = block
                return bytes(result)
            with fixture(raw=self.raw) as root, patch.object(release, '_install_rules',side_effect=wrong), \
                    self.assertRaisesRegex(ValueError, 'installed TM'):
                release.compose_base(self.raw,'IT',charmap=root/'charmap')

    def test_installed_routine_is_read_independently(self):
        with fixture(raw=self.raw) as root:
            result = release.compose_base(self.raw, 'IT', charmap=root/'charmap')
            for pos in (LEARN, SITE, SITE+1, LEARN+135, LEARN+136, LEARN+139):
                wrong = bytearray(result)
                wrong[pos] ^= 1
                with self.subTest(pos=pos), self.assertRaisesRegex(ValueError, 'installed TM'):
                    release.check_tm(ui_verify.Image(bytes(wrong)))

    def test_refuse_wrong_width_or_corrupt_predecessor(self):
        view = ui_verify.Image(self.raw)
        locations = [(view.files[145][1]-512+0x128-1, 'glyph advances'),
                     (view.offset(0x023D7BC0+40, 4), 'Settings label'),
                     (view.offset(bank.ADDRESS+58+2+34, 1), 'Continue label'),
                     (update.identity.container.membri(self.raw)[15][0]+848, 'title and map')]
        for pos, reason in locations:
            data = bytearray(self.raw)
            data[pos] ^= 1
            with self.subTest(reason=reason), patch.object(release, 'VERSION', '1.3.7'), \
                    self.assertRaisesRegex(ValueError, reason):
                release.labels(ui_verify.Image(bytes(data)), 'IT')

    def test_tm_three_labels_and_checksums(self):
        with fixture(raw=self.raw) as root:
            result = release.compose_base(self.raw, 'IT', charmap=root/'charmap')
        image = ui_verify.Image(result)
        self.assertEqual(image.arm(0x0208254C, 136), AFTER)
        self.assertEqual(result[SITE:SITE+2], b'\x07\xd1')
        self.assertEqual(image.arm(0x020825D4, 4), b'\x54\x06\0\0')
        self.assertEqual(self.raw[Y9:Y9+4128], result[Y9:Y9+4128])
        self.assertEqual(image.arm(0x023D7BA4, 4), struct.pack('<I', crc32(result[Y9:Y9+4128])))
        menu = bank.parse(image.arm(bank.ADDRESS, bank.SIZE))
        self.assertEqual(menu[20], release_134.GAME_NAME + NEW)
        self.assertEqual(menu[:20]+menu[21:], [b'\xff\xff']*28)
        member = NARC(image.file(167)).files[51]
        self.assertEqual(member[52400:52414], NEW)
        self.assertEqual(image.arm(0x023D7BE8, 4), struct.pack('<I', crc32(member)))
        graphics = update.identity.container.membri(result)[15][1][848:1232]

        def pixel(x, y):
            tile = (y//8)*6 + x//8
            return (graphics[32*tile + 4*(y%8) + (x%8)//2] >> (4*(x%2))) & 15

        digit = [''.join('#' if pixel(x, y)==14 else '.' for x in range(30, 35)) for y in range(5, 12)]
        self.assertEqual(digit, ['#####', '....#', '...#.', '..#..', '.#...', '.#...', '.#...'])

    def test_only_the_bridge_reaches_the_rocket_check(self):
        with fixture(raw=self.raw) as root:
            image = ui_verify.Image(release.compose_base(self.raw, 'IT', charmap=root/'charmap'))
        event = NARC(image.file(161)).files[146]
        export, x, z, width, depth, _, gate, var = struct.unpack_from('<8H', event, 16)
        self.assertEqual((export, x, z, width, depth, gate, var), (7, 141, 397, 1, 1, 0, 0x61A0))
        script = NARC(image.file(141)).files[260]
        end = 4*export
        start = end + struct.unpack_from('<i', script, end-4)[0]
        self.assertEqual(start, 0x8CA)
        commands = struct.unpack('<8HBiH', script[start:])
        self.assertEqual(commands[:6], (685, 0x8004, 0x8005, 0x8006, 17, 0x8005))
        self.assertEqual(commands[7:9], (28, 1))  # GoToIf equal
        self.assertEqual(commands[10], 2)  # End

        def jump(px, pz, state, y):
            if x <= px < x+width and z <= pz < z+depth and state == gate and y == commands[6]:
                return start + 21 + commands[9]

        # The sole floor at (141,397) is 0xA0000. GetPlayerXYZ halves the object's Y.
        height = ((0xA0000 >> 3) // 4096) // 2
        self.assertEqual(height, 10)
        self.assertIsNone(jump(142, 397, 0, height))
        self.assertIsNone(jump(141, 397, 2, height))
        self.assertEqual([y for y in range(65536) if jump(141, 397, 0, y) is not None], [height])
        self.assertEqual(jump(141, 397, 0, height), 0x7B0)
        self.assertEqual(script, ROUTE_AFTER)

    def test_no_battle_if_rockets_are_already_gone(self):
        with fixture(raw=self.raw) as root:
            image = ui_verify.Image(release.compose_base(self.raw, 'IT', charmap=root/'charmap'))
        script = NARC(image.file(141)).files[260]
        # A mismatched save can dispatch script 7 with 61A0 open and 3FE6 set.
        target = 0x8DF + struct.unpack_from('<i', script, 0x8DB)[0]

        self.assertEqual(target, 0x7B0)
        check, flag, branch, cond, rel, end = struct.unpack_from('<3HBiH', script, target)
        self.assertEqual((check, flag, branch, cond, end), (32, 0x3FE6, 28, 0, 2))
        self.assertEqual(target + 11 + rel, 0x1BF)
        for rockets, mira in ((0, 0), (0, 1), (1, 0), (1, 1)):
            with self.subTest(rockets_hidden=rockets, mira_hidden=mira):
                flags = {0x3FE6: rockets, 0x3FE8: mira}
                self.assertEqual(flags[flag] == cond, not rockets)

    def test_both_alakazam_paths_retain_their_commands_and_share_the_cry(self):
        with fixture(raw=self.raw) as root:
            image = ui_verify.Image(release.compose_base(self.raw, 'IT', charmap=root/'charmap'))
        new = NARC(image.file(141)).files[260]
        old = ROUTE_BEFORE
        self.assertEqual(new[0x368:0x375], old[0x368:0x375])
        self.assertEqual(new[0x379:0x38E], old[0x379:0x38E])  # FacePlayer when set
        cry = 0x379 + struct.unpack_from('<i', new, 0x375)[0]
        self.assertEqual(cry, 0x37B)  # skip FacePlayer when clear
        self.assertEqual(new[cry:cry+19], old[0x7AA:0x7BD])

    def test_require_the_named_archive_and_whole_mira_preimage(self):
        broken = bytearray(self.raw)
        archive = ui_verify.Image(self.raw).files[141][0]
        struct.pack_into('<I', broken, archive+28+8*260+4, 0xFFFFFFFF)
        for raw, error in ((cartridge(scripts_id=142), 'script archive'),
                           (bytes(broken), 'member span'),
                           (cartridge(script=route_47(10)), 'Mira preimage'),
                           (cartridge(script=ROUTE_AFTER), 'Mira preimage'),
                           (cartridge(script=ROUTE_BEFORE[:-1]), 'Mira preimage'),
                           (cartridge(script=b'X'+ROUTE_BEFORE[1:]), 'Mira preimage')):
            with self.subTest(error=error), fixture(raw=raw) as root, self.assertRaisesRegex(ValueError, error):
                release.compose_base(raw, 'IT', charmap=root/'charmap')

    def test_require_export_height_operand_and_branch_even_with_matching_pins(self):
        for pos in (24, 36, 0x36E, 0x375, 0x379, 0x37B, 0x7A8, 0x7AA, 0x7B0, 0x7BB,
                    0x8CA, 0x8D4, 0x8D6, 0x8DA, 0x8DB, 0x8DF):
            script = bytearray(ROUTE_BEFORE)
            script[pos] ^= 1
            raw = cartridge(script=bytes(script))
            with self.subTest(pos=pos), fixture(raw=raw) as root, patch.object(release, 'MIRA_PREIMAGE', sha(script)), \
                    self.assertRaisesRegex(ValueError, 'Mira guard'):
                release.compose_base(raw, 'IT', charmap=root/'charmap')

    def test_reject_omitted_wider_extra_or_overlapping_mira_edits(self):
        image = ui_verify.Image(self.raw)
        base = self.raw.index(ROUTE_BEFORE)
        names = ('alakazam-cry', 'mira-rockets', 'mira-height', 'mira-branch')
        route = [(name, base+start, ROUTE_AFTER[start:end])
                 for name, (start, end) in zip(names, ROUTE_SPANS, strict=True)]
        with fixture(raw=self.raw) as root:
            others = release.labels(image, 'IT')
            wrong = [route+[('extra', 0x3300, b'A')]]
            for i, (name, pos, data) in enumerate(route):
                rest = route[:i] + route[i+1:]
                wrong.extend((rest, rest+[(name, pos, data+b'X')]))
            for rows in wrong:
                with self.subTest(rows=rows), patch.object(release.previous, 'finalize', return_value=others+rows), \
                        self.assertRaisesRegex(ValueError, 'edit set'):
                    release.edits(image, 'IT')
            with patch.object(release, 'labels', return_value=[('overlap', base+0x7B0, b'X')]), \
                    self.assertRaisesRegex(ValueError, 'Overlap'):
                release.edits(image, 'IT')

    def test_mira_postimage_is_checked_independently(self):
        with fixture(raw=self.raw) as root, patch.object(release, 'MIRA_POSTIMAGE', sha(route_47(10))), \
                self.assertRaisesRegex(ValueError, 'installed Mira'):
            release.compose_base(self.raw, 'IT', charmap=root/'charmap')

    def test_shared_edits_and_tm_call_with_synthetic_gameplay_backend(self):
        with fixture(raw=self.raw) as root:
            result = bytearray(release.compose_base(self.raw, 'IT', charmap=root/'charmap'))
        view = ui_verify.Image(self.raw)
        title = update.identity.container.membri(self.raw)[15][0] + 848
        text = view.offset(bank.ADDRESS, bank.SIZE)
        entry = struct.unpack_from('<H', self.raw, text+2*20)[0]
        member = view.files[167][0]+35380
        for offset, size in [(title, 384), (text+entry+34+10, 1),
                             (member+52400+10, 1), (view.offset(0x023D7BE8, 4), 4)]:
            result[offset:offset+size] = self.raw[offset:offset+size]
        self.assertEqual(result[SITE+1], 0xD1)
        result[LEARN+TM_OFFSET:LEARN+TM_OFFSET+4] = BEFORE[TM_OFFSET:TM_OFFSET+4]
        base = self.raw.index(ROUTE_BEFORE)
        self.assertEqual(sum(a != b for a, b in zip(ROUTE_BEFORE, ROUTE_AFTER, strict=True)), 14)
        for start, end in ROUTE_SPANS:
            self.assertEqual(result[base+start:base+end], ROUTE_AFTER[start:end])
            result[base+start:base+end] = ROUTE_BEFORE[start:end]
        self.assertEqual(sha(result), sha(self.raw))

    def test_foreign_menu_descriptor_refused_on_an_otherwise_valid_input(self):
        image = ui_verify.Image(self.raw)
        wrong = bytearray(self.raw)
        wrong[image.offset(0x023D7C00+44, 4)] ^= 1
        with fixture(raw=wrong) as root, self.assertRaisesRegex(ValueError, 'guide descriptor'):
            release.compose_base(bytes(wrong), 'IT', charmap=root/'charmap')


def build(root, verify=False):
    return release.build(root/'inputs', root/'output', charmap=root/'charmap', verify_only=verify)


def fake_options(raw, language, charmap):
    """Keep the real base stage and mark one byte in lieu of compiling Options."""
    data = bytearray(release.compose_base(raw, language, charmap=charmap))
    data[0x3300] = 1
    return bytes(data)


def fake_first(raw, language, charmap):
    if raw[0x3300:0x3302] != b'\x01\0' or language not in LANGUAGES or charmap.read_bytes() != b'font':
        raise ValueError('incorrect first setup handoff')
    return raw[:0x3301] + b'\x02' + raw[0x3302:]


def fake_summary(raw, language, charmap):
    if raw[0x3300:0x3303] != b'\x01\x02\0' or language not in LANGUAGES or charmap.read_bytes() != b'font':
        raise ValueError('incorrect Summary Guide handoff')
    return raw[:0x3302] + b'\x03' + raw[0x3303:]


class BuildTests(unittest.TestCase):
    def test_release_checks_generated_base_before_installing_challenge(self):
        raw = cartridge()
        previous = dict(bytes=len(raw), sha256=sha(raw))
        with fixture(raw=raw) as root, patch.object(options_hg, 'previous', return_value=previous), \
                patch.object(challenge, 'fixed', return_value=object()), \
                patch.object(challenge, 'authenticated', wraps=challenge.authenticated) as authenticate:
            with self.assertRaisesRegex(ValueError, 'unmodified 1.3.7 base for IT'):
                release.compose(raw, 'IT', charmap=root/'charmap')
            authenticate.assert_called_once_with(release.compose_base(raw, 'IT', charmap=root/'charmap'), 'IT')

    def test_release_and_intermediate_targets_are_distinct(self):
        manifest = release_134.DISTRIBUTION / 'game-1.3.7.json'
        self.assertNotEqual(manifest, challenge.INDEX)
        self.assertEqual(sha(challenge.INDEX.read_bytes()), challenge.MAN)
        base = json.loads(challenge.INDEX.read_bytes())['targets']
        targets = json.loads(manifest.read_bytes())['targets']
        self.assertEqual({k: row['sha256'] for k, row in targets.items()}, summary.TARGETS)
        for language in LANGUAGES:
            self.assertEqual(base[language]['bytes'], targets[language]['bytes'])
            self.assertEqual(len({base[language]['sha256'], challenge.TARGETS[language],
                                  options_hg.TARGETS[language], first.TARGETS[language],
                                  targets[language]['sha256']}), 5)

    def test_intermediate_cli_requires_its_own_manifest_and_never_runs_options(self):
        with fixture(all_languages=True) as root, patch.object(options_hg, 'build') as final:
            manifest = root / challenge.INDEX.name
            contract = json.loads(challenge.INDEX.read_bytes())
            output = root / 'output'
            for language in LANGUAGES:
                data = release.compose_base((root/'inputs'/f'{language}.nds').read_bytes(),
                                            language, charmap=root/'charmap')
                contract['targets'][language].update(bytes=len(data), sha256=sha(data))
            manifest.write_text(json.dumps(contract))
            args = [str(root/'inputs'), str(output), '--charmap', str(root/'charmap'), '--base-only']
            with patch.object(challenge, 'INDEX', manifest):
                with self.assertRaisesRegex(ValueError, 'unexpected 1.3.7 input manifest'):
                    release.build(root/'inputs', output, charmap=root/'charmap', base_only=True)
                self.assertFalse(output.exists())
                with patch.object(challenge, 'MAN', sha(manifest.read_bytes())):
                    for action in ('build', 'verify'):
                        with redirect_stdout(StringIO()) as out:
                            release.main([action, *args])
                        self.assertEqual(json.loads(out.getvalue()), contract)
            final.assert_not_called()
            self.assertFalse((output / 'game-1.3.7.json').exists())
            self.assertEqual(json.loads((output / manifest.name).read_bytes()), contract)
            self.assertEqual((output/'IT.nds').read_bytes()[0x3300], 0)

    def test_invalid_charmap_version_or_output_never_create_targets(self):
        with fixture() as root:
            with patch.object(release, 'VERSION', None), self.assertRaisesRegex(ValueError, 'admitted'):
                build(root)
            (root/'charmap').write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError, 'charmap'):
                build(root)
            self.assertFalse((root/'output').exists())
            (root/'charmap').write_bytes(b'font')
            (root/'output').symlink_to(root/'missing')
            with self.assertRaisesRegex(ValueError, 'directory'):
                build(root)
            self.assertTrue((root/'output').is_symlink())

    def test_all_inputs_checked_before_staging(self):
        with fixture(all_languages=True) as root:
            (root/'inputs'/'DE.nds').write_bytes(b'wrong')
            initial = set(root.iterdir())
            with self.assertRaisesRegex(ValueError, 'DE 1.3.6 ROM identity'):
                build(root)
            self.assertEqual(set(root.iterdir()), initial)

    @patch.object(summary, 'apply', fake_summary)
    @patch.object(first, 'apply', fake_first)
    @patch.object(options_hg, 'build', fake_options)
    def test_reject_stale_target_contract_without_publishing(self):
        with fixture(all_languages=True) as root:
            (root/'game-1.3.7.json').write_text('{}')
            initial = set(root.iterdir())
            with self.assertRaisesRegex(ValueError, 'game contract'):
                build(root)
            self.assertEqual(set(root.iterdir()), initial)

    @patch.object(summary, 'apply', fake_summary)
    @patch.object(first, 'apply', fake_first)
    @patch.object(options_hg, 'build', fake_options)
    def test_cli_build_and_verify_all_five_and_refuse_changed_results(self):
        with fixture(all_languages=True) as root:
            output = root/'output'
            manifest = output/'game-1.3.7.json'
            arguments = [str(root/'inputs'), str(output), '--charmap', str(root/'charmap')]
            with redirect_stdout(StringIO()) as out:
                release.main(['build', *arguments])
            contract = json.loads(out.getvalue())
            self.assertTrue(manifest.is_file())
            self.assertFalse((output / challenge.INDEX.name).exists())
            self.assertEqual(contract, json.loads(manifest.read_text()))
            self.assertEqual(contract['version'], '1.3.7')
            self.assertEqual(set(contract['targets']), set(LANGUAGES))
            for lang in LANGUAGES:
                data = (output/f'{lang}.nds').read_bytes()
                self.assertEqual(data[0x3300:0x3303], b'\x01\x02\x03')
                self.assertEqual(data[LEARN:LEARN+136], AFTER)
                self.assertEqual(NARC(ui_verify.Image(data).file(141)).files[260], ROUTE_AFTER)
                self.assertEqual(contract['targets'][lang], dict(
                    bytes=len(data), sha256=sha(data), name=f'Sacred Gold Plus 1.3.7 {lang}.nds'))
            with self.assertRaisesRegex(ValueError, 'directory'):
                build(root)
            with self.assertRaises(FileNotFoundError):
                build(root, verify=True)
            (root/'game-1.3.7.json').write_bytes(manifest.read_bytes())
            with redirect_stdout(StringIO()) as out:
                release.main(['verify', *arguments])
            self.assertEqual(json.loads(out.getvalue()), contract)
            manifest.write_text('{}')
            with self.assertRaisesRegex(ValueError, 'output contract'):
                build(root, verify=True)
            manifest.write_text(json.dumps(contract))
            wrong = bytearray((output/'IT.nds').read_bytes())
            wrong[0x3300] ^= 1
            (output/'IT.nds').write_bytes(wrong)
            with self.assertRaisesRegex(ValueError, 'IT disk readback'):
                build(root, verify=True)
            self.assertEqual((output/'IT.nds').read_bytes(), wrong)
