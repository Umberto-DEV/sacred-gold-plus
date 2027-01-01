"""Synthetic archives, labels, widths and ARM mappings. No candidate files."""
from hashlib import sha256
from pathlib import Path
import struct
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zlib import crc32

from ndspy.narc import NARC
from sgp131 import archives, guide_content, ui_compile

from sgp131.rules137.options_hg import guide_labels as patcher


EXTRA = "016C=Í\n0188=é\n01B3=’\n"
CODEC = ui_compile.module(
    ui_compile.SOURCE / "features/options/tools/codifica_testo.py", "test_f21_codec")
TABLE = CODEC._base()
TABLE.update({"Í": 0x16C, "é": 0x188, "/": 0x1B1, "’": 0x1B3})
WIDTHS = bytes([6]) * 509
ARM = {patcher.LABELS: 0x300, patcher.GUIDE_CONFIG: 0x600, patcher.FONT_CRC: 0x660}


def words(text):
    return tuple(CODEC.codifica(text, TABLE))


def label_block():
    return (struct.pack("<12H", 24, 36, *range(48, 68, 2))
            + struct.pack("<6H", *words("Guide")) + b"x" * 412)


def graph():
    page = dict(lines=[words("Pokemon’s turn and Pokémon."), words("aPokemon Pokemon2.")],
                reference=1002)
    return [dict(id=4, title=words("Special Pokemon"), entries=[
        dict(id=1001, title=words("Title"), pages=[page, page]),
        dict(id=1002, title=words("Link"), pages=[dict(lines=[words("A hint.")], reference=1001)])
    ])]


class SyntheticImage:
    def __init__(self, raw):
        self.raw = raw
        self.files = {145: (768 + 1024, 768 + 1024 + FONT_BYTES),
                      156: (768 + 1024 + FONT_BYTES, len(raw))}

    def file(self, number):
        start, end = self.files[number]
        return self.raw[start:end]

    def offset(self, address, length):
        base = next(a for a in ARM if 0 <= address - a < (448 if a == patcher.LABELS else 64))
        return ARM[base] + address - base

    def arm(self, address, length):
        start = self.offset(address, length)
        return self.raw[start:start + length]


FONT = bytearray(0x7F50)
struct.pack_into("<I", FONT, 4, len(FONT))


def make_narc(files):
    archive = NARC.fromFilesAndNames(files)
    archive.endiannessOfBeginning = ">"
    return archive.save()


FONT_NARC = make_narc([bytes(FONT) + WIDTHS])
FONT_BYTES = len(FONT_NARC)


def synthetic(member=None):
    if member is None:
        member = guide_content.pack_graph(graph())
    archive = make_narc([b"fade"] * 829 + [member])
    spans, _, _, base = archives._geometry(archive)
    prefix = bytearray(768 + 1024)
    prefix[0x300:0x300 + 448] = label_block()
    start = len(prefix) + FONT_BYTES
    size = start + len(archive)
    struct.pack_into("<I", prefix, 0x660, crc32(WIDTHS))
    struct.pack_into("<16I", prefix, 0x600, 0x31435247, 1, 0, 0, 156, start, size, size,
                     len(archive), base + spans[-1][0], len(member), crc32(member), 1, 2, 0, 0)
    return bytes(prefix) + FONT_NARC + archive


class Tests(unittest.TestCase):
    def test_guide_descriptor_binds_the_requested_language(self):
        blob = bytearray(synthetic())
        for language, index in patcher.LANGUAGE_IDS.items():
            with self.subTest(language=language):
                struct.pack_into("<I", blob, ARM[patcher.GUIDE_CONFIG] + 8, index)
                image = SyntheticImage(bytes(blob))
                _, member = patcher.guide_member(image, language)
                self.assertEqual(member, guide_content.pack_graph(graph()))
                with self.assertRaisesRegex(ValueError, "descriptor"):
                    patcher.guide_member(image, "IT" if language == "EN" else "EN")

    def test_layout_covers_every_category_topic_and_article_page(self):
        # Eight-pixel glyphs let the test reach each boundary exactly.
        widths = bytes([8]) * 509
        data = []
        for _ in range(4):
            entries = []
            for _ in range(5):
                page = dict(lines=[words("a" * 26)] * 7)
                entries.append(dict(title=words("b" * 26), pages=[page]))
            data.append(dict(title=words("c" * 17), entries=entries))

        def verify():
            return patcher.measure_layout(data, widths, TABLE, "Guide")

        self.assertEqual(verify(), dict(categories=4, topics=20, pages=20, lines=140,
                                        tab=136, topic=208, line=208, counter=24))
        last = data[-1]
        topic = last["entries"][-1]
        for obj, change in (
            (last, dict(title=words("c" * 18))),
            (last, dict(entries=last["entries"][:4])),
            (topic, dict(title=words("b" * 27))),
            (topic["pages"][0], dict(lines=[words("a" * 27)])),
            (topic["pages"][0], dict(lines=[words("a")] * 8)),
        ):
            with self.subTest(change=list(change)), patch.dict(obj, change), self.assertRaises(ValueError):
                verify()
        with self.assertRaises(ValueError):
            patcher.measure_layout(data[:3], widths, TABLE, "Guide")
        # A long list still has to fit the largest n/total in its own tab.
        digits = bytearray(widths)
        digits[TABLE["1"] - 1] = 16
        with patch.dict(last, entries=[topic] * 11), self.assertRaisesRegex(ValueError, "counter"):
            patcher.measure_layout(data, digits, TABLE, "Guide")

    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.charmap = Path(work.name) / "mini.txt"
        self.charmap.write_text(EXTRA)

    def local(self, data, locale):
        with patch.object(guide_content, "CHARMAP_SHA256", sha256(EXTRA.encode()).hexdigest()), \
                patch.dict(patcher.BASE_PINS, {locale: sha256(data).hexdigest()}), \
                patch.object(patcher.ui_verify, "Image", SyntheticImage), \
                patch.object(patcher.mechanics_stages, "check_ui_seeds", return_value={"same": 1}):
            return patcher.localize(data, locale, self.charmap)

    def test_native_codec_and_width_guard(self):
        for lang, name in (("ES", "GUÍA"), ("DE", "HILFE")):
            before = label_block()
            after = patcher.icon_label(before, lang, TABLE, WIDTHS)
            self.assertEqual(struct.unpack_from(f"<{len(name) + 1}H", after, 24), words(name))
            self.assertEqual((before[:24], before[36:]), (after[:24], after[36:]))
        self.assertEqual(TABLE["Í"], 0x16C)
        self.assertEqual((TABLE["e"], TABLE["é"]), (0x149, 0x188))
        with self.assertRaisesRegex(ValueError, "72-pixel"):
            patcher.icon_label(label_block(), "DE", TABLE, bytes([15]) * 509)
        with self.assertRaisesRegex(ValueError, "preimage"):
            patcher.icon_label(bytes(448), "ES", TABLE, WIDTHS)

    def test_exact_pc_stage_required_before_other_reads(self):
        for locale in ("EN", "ES", "DE", "IT", "FR"):
            with self.assertRaisesRegex(ValueError, "exact PC-stage"):
                patcher.localize(b"synthetic", locale, Path("does-not-exist"))

    def test_icon_adapter_touches_only_one_slot(self):
        before = synthetic()
        for locale in ("ES", "DE"):
            with self.subTest(locale=locale):
                after = self.local(before, locale)
                start, end = 0x300 + 24, 0x300 + 36
                self.assertEqual((before[:start], before[end:]), (after[:start], after[end:]))
                self.assertNotEqual(before[start:end], after[start:end])

    def test_english_adapter_preserves_graph_offsets_and_other_banks(self):
        before = synthetic()
        after = self.local(before, "EN")
        a, old = patcher.guide_member(SyntheticImage(before))
        b, new = patcher.guide_member(SyntheticImage(after))
        self.assertEqual((a, len(old)), (b, len(new)))
        changed = [i for i, (x, y) in enumerate(zip(old, new, strict=True)) if x != y]
        self.assertEqual(len(changed), 2)
        for i in changed:
            self.assertEqual(i % 2, 0)
            self.assertEqual((old[i], new[i]), (0x49, 0x88))
        expected = graph()
        expected[0]["title"] = words("Special Pokémon")
        expected[0]["entries"][0]["pages"][0]["lines"][0] = words("Pokémon’s turn and Pokémon.")
        guide_content.verify_content(new, expected)
        crc = ARM[patcher.GUIDE_CONFIG] + 44
        self.assertEqual((after[:crc], after[crc + 4:b], after[b + len(new):]),
                         (before[:crc], before[crc + 4:a], before[a + len(old):]))

    def test_english_rejects_wider_glyph_and_damaged_descriptor(self):
        widths = bytearray(WIDTHS)
        widths[TABLE["é"] - 1] = 7
        with self.assertRaisesRegex(ValueError, "increases"):
            patcher.accent_guide(guide_content.pack_graph(graph()), TABLE, widths)
        before = bytearray(synthetic())
        before[0x600 + 44] ^= 0xFF
        with self.assertRaisesRegex(ValueError, "descriptor"):
            self.local(bytes(before), "EN")


if __name__ == "__main__":
    unittest.main()
