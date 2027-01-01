"""Localize the field icon and English Guide in the verified PC build."""
from hashlib import sha256
from pathlib import Path
import struct
from zlib import crc32

from ndspy.narc import NARC
from sgp131 import archives, guide_content, mechanics_stages, menu_patch, ui_compile, ui_verify
from sgp131.ui_resource import LANGUAGE_IDS

BASE_PINS = {
    "DE": "28d3af245bd19c3363e800a91ea8881529c4d3196de54085645e981d1864826c",
    "EN": "35c5d2d06c5a0c89de930e05966cc48e5ed107d57cb0a209dd776210cc2437a2",
    "ES": "0a32b1d5b71cebce7142aa1294d632022377fcdfe0f35eb44ff62bff03b66401",
}
ICON_TEXT = {"ES": "GUÍA", "DE": "HILFE"}
LABELS = 0x023D7C40
LABEL_BYTES = 448
FONT_FILE = 145
FONT_CRC = 0x023D7BC0 + 11 * 4
GUIDE_CONFIG = 0x023D7C00
GUIDE_FILE = 156
GUIDE_MEMBER = 829
EOS = 0xFFFF


def require(condition, message):
    if not condition:
        raise ValueError(message)


def glyphs(text, table):
    words = tuple(table[char] for char in text)
    require(all(type(word) is int and 1 <= word <= 509 for word in words),
            "Guide glyph domain")
    return words


def advance(words, widths):
    values = tuple(widths[word - 1] for word in words)
    require(all(0 < value <= 16 for value in values), "Guide font advances")
    return sum(values)


def icon_label(labels, language, table, widths):
    """Replace the legacy label's display slot, retaining every other byte."""
    require(len(labels) == LABEL_BYTES, "Guide label envelope")
    start, limit = struct.unpack_from("<HH", labels)
    old = struct.pack("<6H", *glyphs("Guide", table), EOS)
    require((start, limit) == (24, 36) and labels[start:limit] == old,
            "Guide icon label preimage")
    words = glyphs(ICON_TEXT[language], table)
    require(advance(words, widths) <= 72, "Guide icon label exceeds 72-pixel window")
    new = struct.pack(f"<{len(words) + 1}H", *words, EOS)
    require(len(new) <= limit - start, "Guide icon slot overflow")
    return labels[:start] + new + labels[start + len(new):]


def string_offsets(data):
    """Enumerate addresses after the independent SGG1 parser validates them."""
    categories, entries = struct.unpack_from("<2H", data, 8)
    offsets = {struct.unpack_from("<I", data, 20 + 12 * ci)[0] for ci in range(categories)}
    pages = set()
    for ei in range(entries):
        row = 12 + 12 * categories + 16 * ei
        count, _, title, page_table = struct.unpack_from("<HHII", data, row + 4)
        offsets.add(title)
        pages.update(struct.unpack_from(f"<{count}I", data, page_table))
    for page in pages:
        count = struct.unpack_from("<H", data, page)[0]
        offsets.update(struct.unpack_from(f"<{count}I", data, page + 4))
    return offsets


def accent_guide(data, table, widths):
    """Keep offsets, line breaks, all IDs and links while correcting one EN term."""
    graph = guide_content.read_content(data)
    plain = glyphs("Pokemon", table)
    accent, = glyphs("é", table)
    require(advance((accent,), widths) <= advance((plain[3],), widths),
            "EN accent increases text width")
    word_chars = {word for char, word in table.items() if char.isalnum() or char == "_"}
    length = len(plain)

    def sites(words):
        for start in range(len(words) - length):
            end = start + length
            if (words[start:end] == plain and (not start or words[start - 1] not in word_chars)
                    and words[end] not in word_chars):
                yield start + 3

    def corrected(words):
        result = list(words)
        for index in sites(words):
            result[index] = accent
        return tuple(result)

    result = bytearray(data)
    changed = 0
    for start in sorted(string_offsets(data)):
        end = start
        while struct.unpack_from("<H", data, end)[0] != EOS:
            end += 2
        words = struct.unpack_from(f"<{(end - start) // 2 + 1}H", data, start)
        for index in sites(words):
            struct.pack_into("<H", result, start + 2 * index, accent)
            changed += 1
    require(changed, "EN Guide has no Pokemon preimage")
    for category in graph:
        category["title"] = corrected(category["title"])
        for entry in category["entries"]:
            entry["title"] = corrected(entry["title"])
            for page in entry["pages"]:
                page["lines"] = [corrected(line) for line in page["lines"]]
    result = bytes(result)
    guide_content.verify_content(result, graph)
    return result


def guide_member(image, language="EN"):
    """Read the actual member and verify all fields against the NitroFS view."""
    archive = image.file(GUIDE_FILE)
    spans, _, payload, archive_offset = archives._geometry(archive)
    require(len(spans) == GUIDE_MEMBER + 1, "Guide message archive member count")
    start, end = spans[GUIDE_MEMBER]
    member = bytes(payload[start:end])
    offset = archive_offset + start
    require(member[:4] == b"SGG1" and member == archive[offset:offset + len(member)],
            "Guide message member")
    cats, entries = struct.unpack_from("<HH", member, 8)
    config = (0x31435247, 1, LANGUAGE_IDS[language], 0, GUIDE_FILE, *image.files[GUIDE_FILE],
              len(image.raw), len(archive), offset, len(member), crc32(member),
              cats, entries, 0, 0)
    require(struct.unpack("<16I", image.arm(GUIDE_CONFIG, 64)) == config,
            "Guide descriptor disagrees with archive")
    return image.files[GUIDE_FILE][0] + offset, member


def read_widths(image):
    font = NARC(image.file(FONT_FILE)).files[0]
    start = struct.unpack_from("<I", font, 4)[0]
    require(start == 0x7F50 and len(font) == start + 509, "Guide font geometry")
    widths = font[start:]
    require(image.arm(FONT_CRC, 4) == struct.pack("<I", crc32(widths)),
            "Guide font-width CRC")
    return widths


def measure_layout(categories, widths, table, title):
    """Check all reachable sheets using the same advances as gr_build."""
    require(len(categories) == 4, "Guide needs four categories")
    maxima = dict(tab=advance(glyphs(title, table), widths), topic=0, line=0, counter=0)
    counts = dict(categories=len(categories), topics=0, pages=0, lines=0)

    def measure(field, text):
        require(1 < len(text) <= 128 and text[-1] == EOS, "Guide single-line text")
        maxima[field] = max(maxima[field], advance(text[:-1], widths))

    def counters(items):
        total = len(items)
        for pos in range(1, total + 1):
            number = glyphs(f"{pos}/{total}", table)
            maxima["counter"] = max(maxima["counter"], advance(number, widths))

    counters(categories)
    for category in categories:
        measure("tab", category["title"])
        entries = category["entries"]
        require(len(entries) >= 5, "Guide topic sheet needs five rows")
        counters(entries)
        for entry in entries:
            counts["topics"] += 1
            measure("topic", entry["title"])
            counters(entry["pages"])
            for page in entry["pages"]:
                counts["pages"] += 1
                require(1 <= len(page["lines"]) <= 7, "Guide page line count")
                for line in page["lines"]:
                    counts["lines"] += 1
                    measure("line", line)
    for field, limit in (("tab", 136), ("topic", 208), ("line", 208), ("counter", 56)):
        require(0 < maxima[field] <= limit, f"Guide {field} exceeds its {limit}-pixel area")
    return {**counts, **maxima}


def character_table(charmap):
    require(sha256(Path(charmap).read_bytes()).hexdigest() == guide_content.CHARMAP_SHA256,
            "Guide charmap identity")
    codec = ui_compile.module(
        ui_compile.SOURCE / "features/options/tools/codifica_testo.py", "guide_layout_codec")
    return codec.carica_charmap(charmap)[0]


def verify_layout(data, language, charmap):
    """Read back the final SGG1 member, including translated text and links."""
    from localization.catalogue import ui_catalogue

    image = ui_verify.Image(data)
    _, member = guide_member(image, language)
    table = character_table(charmap)
    strings = {item["name"]: item["text"][language] for item in ui_catalogue()["entries"]}
    require(strings["FORMAT_POOL"].startswith("0123456789/"), "Guide counter alphabet")
    return measure_layout(guide_content.read_content(member), read_widths(image),
                          table, strings["GUIDE_TITLE"])


def localize(data: bytes, language: str, charmap: Path) -> bytes:
    """Derive one candidate from the exact per-language PC-stage input."""
    require(type(data) is bytes and language in BASE_PINS
            and sha256(data).hexdigest() == BASE_PINS[language], "Expected exact PC-stage preimage")
    table = character_table(charmap)
    image = ui_verify.Image(data)
    seed = mechanics_stages.check_ui_seeds(data)
    widths = read_widths(image)
    if language in ICON_TEXT:
        labels = image.arm(LABELS, LABEL_BYTES)
        expected = icon_label(labels, language, table, widths)
        start, limit = struct.unpack_from("<HH", labels)
        edits = [("guide-icon-label", image.offset(LABELS + start, limit - start),
                  expected[start:limit])]
    else:
        member_offset, member = guide_member(image)
        expected = accent_guide(member, table, widths)
        require(len(expected) == len(member), "Guide message member size")
        edits = [("guide-en-copy", member_offset, expected),
                 ("guide-en-crc32", image.offset(GUIDE_CONFIG + 44, 4),
                  struct.pack("<I", crc32(expected)))]
    edits = menu_patch.ordered(data, edits)
    result = menu_patch.apply(data, edits)
    menu_patch.readback(data, result, edits)
    require(mechanics_stages.check_ui_seeds(result) == seed, "Guide UI seed drift")
    installed = ui_verify.Image(result)
    if language in ICON_TEXT:
        require(installed.arm(LABELS, LABEL_BYTES) == expected, "Guide icon label readback")
    else:
        require(guide_member(installed) == (member_offset, expected), "EN Guide member readback")
    return result
