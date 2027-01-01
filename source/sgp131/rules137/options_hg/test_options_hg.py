"""Host tests for the shipped Options controller and renderer with synthetic inputs."""
from pathlib import Path
import re
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from localization.catalogue import ui_catalogue
from sgp12.rom import sha
from sgp131 import guide_content, ui_copy, release_137
from sgp131.rules137.challenge.menu import rule_menu as menu
from sgp131.rules137.challenge.settings import variant as e2
from sgp131.rules137.challenge.settings.check_widths import directory
from sgp131.rules137.options_hg import scena
from sgp131.rules137.settings import pace, variant as base

HERE = Path(__file__).resolve().parent
LANGUAGES = ("IT", "EN", "FR", "ES", "DE")
CHOICES = {
    "IT": ("Sì", "No"), "EN": ("Yes", "No"), "FR": ("Oui", "Non"),
    "ES": ("Sí", "No"), "DE": ("Ja", "Nein"),
}
INPUT_PAGES = """
static unsigned hg_pages(const SettingsState *s) {
    unsigned row = hg_help_row(s);
    if (row == RULE_PROFILE_ROW) return 3;
    if (row == SETTINGS_FRAME || (s->info_origin == SETTINGS_SEARCH && row == SETTINGS_TARGET)) return 2;
    return 1;
}
"""
HOST_POINTERS = """
static unsigned sr_ram(const void *p, unsigned n, unsigned alignment) {
    return p && n && !((uintptr_t)p & (alignment - 1));
}
static unsigned sr_overlap(const void *a, unsigned an, const void *b, unsigned bn) {
    return (uintptr_t)a < (uintptr_t)b + bn && (uintptr_t)b < (uintptr_t)a + an;
}
"""


def controller():
    # The scene generator selects the real reducer. The next unit starts at
    # the shared renderer header, before the hardware-specific app structures.
    generated = scena.scene_source([], 0, language="IT", charmap=None)
    return generated[:generated.index(e2.render_header())]


def owner_contract():
    # Extract the real pure request/model checks without the ARM owner stores.
    from sgp131.rules137.options_hg import color_owner
    owners = color_owner.owner()
    start = owners.index("static int orequest(")
    end = owners.index("ENTRY U32 settings_final_check(", start)
    return base.owner_test(owners) + owners[start:end]


def host_run(source, flags=("-O2",), input_data=None):
    with tempfile.TemporaryDirectory(prefix="options-hg-test-") as name:
        executable = Path(name) / "host"
        compiled = subprocess.run(
            ["clang", "-I", base.UI, "-std=c11", "-Wall", "-Wextra", "-Werror",
             *flags, "-x", "c", "-", "-o", str(executable)],
            input=source, text=True, capture_output=True, timeout=30,
        )
        if compiled.returncode:
            raise AssertionError(compiled.stderr)
        result = subprocess.run([executable], input=input_data,
                                check=False, capture_output=True, timeout=30)
        if result.returncode:
            raise AssertionError((result.stderr or result.stdout).decode("utf-8", errors="replace"))
        return result.stdout.decode().strip()


def synthetic_copy(language, copy, charmap):
    assets = Path(scena.__file__).parent / "input"
    source_text = "".join(path.read_text() for path in sorted(assets.glob("*.py")))
    glyph_text = ("".join(entry["text"][language] for entry in copy["entries"])
                  + "".join(menu.lines(language)) + "".join(pace.LABELS[language])
                  + "".join(CHOICES[language]) + source_text + "Mon 0123456789 SGP v.")
    alphabet = sorted(set(glyph_text) - {"\n"})
    if len(alphabet) > 253:
        raise AssertionError("synthetic character map exceeds 253 glyph IDs")
    table = {character: index for index, character in enumerate(alphabet, start=257)}
    widths = bytes([4]) * 509

    def encode(text):
        return [0xE000 if character == "\n" else table[character] for character in text] + [65535]

    rows, _ = ui_copy.encode_catalogue(copy, language, encode, widths)
    rows.update({0x1000 + n: encode(f"Mon {n}") for n in range(1, 494)})
    bank = menu.encode(menu.lines(language), table, widths).ljust(menu.TEXT_CAPACITY, b"\0")
    walking = pace.encode(pace.LABELS[language], table, widths)
    codec = SimpleNamespace(carica_charmap=lambda path: (table, None))
    with patch.object(guide_content, "CHARMAP_SHA256", sha(charmap.read_bytes())), \
         patch.object(scena.ui, "module", return_value=codec):
        source = scena.render(0, language, charmap)
    encoded = re.search(r"\\n\.byte ([0-9,]+)\\n\.size hg_txt", source)
    if not encoded:
        raise AssertionError("missing text table")
    values = bytes(map(int, encoded[1].split(",")))
    lines = []
    for index in range(2):
        slot = 24 + 2 * (2 * values[22] + 2 + index)
        offset = int.from_bytes(values[slot:slot + 2], "little")
        codes = values[offset:values.index(0, offset)]
        lines.append("".join(alphabet[code - 1] for code in codes))
    if tuple(lines) != CHOICES[language]:
        raise AssertionError(f"unlocalized confirmation in {language}")
    start = source.index("__asm__(", source.index("#define HG_OFFSET"))
    end = source.index("extern const unsigned char hg_txt[];", start)
    array = "static const unsigned char hg_txt[]={" + encoded[1] + "};\n"
    source = source[:start] + array + source[end + len("extern const unsigned char hg_txt[];"):]
    source = scena.cut(source, "static unsigned sr_ram", "static unsigned sr16", HOST_POINTERS)
    title = ','.join(map(str, encode(f"SGP v{release_137.VERSION}")))
    source = '#define EXPECTED_HEADER {' + title + '}\n' + source
    return source, b"".join((widths, bank, walking, directory(rows)))


def renderer(source):
    raw = Path(menu.__file__).with_suffix(".c").read_text()
    decoder = raw[raw.index("ENTRY u32 rules_text"):raw.index("typedef struct { u16 max")].replace("ENTRY ", "")
    header = """
#include <stdint.h>
typedef unsigned u32;
typedef unsigned short u16;
static unsigned char text[1152] __attribute__((aligned(4)));
static unsigned short walking[8*48];
#define PACE_TEXT walking
#define TEXT text
#define RULE_TEXT rules_text
"""
    return controller() + e2.render_header() + header + decoder + source + (HERE / "test_layout.c").read_text()


class OptionsHostTests(unittest.TestCase):
    def test_controller_and_owner_protocol(self):
        source = controller() + INPUT_PAGES + owner_contract()
        drivers = {
            "test_options.c": "1024 menus, native/Plus, confirmation, release gate, Shiny",
            "test_search.c": "inline target, sparse methods, two selectors, contextual help, prepare edge",
        }
        for file, result in drivers.items():
            for flags in (("-Oz",), ("-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover=all")):
                with self.subTest(driver=file, flags=flags):
                    driver = f'\n#line 1 "{file}"\n' + (HERE / file).read_text()
                    self.assertEqual(host_run(source + driver, flags), result)

    def test_planner_with_synthetic_locale_fonts(self):
        copy = ui_catalogue()
        with tempfile.TemporaryDirectory(prefix="options-hg-font-") as name:
            charmap = Path(name) / "synthetic-charmap"
            charmap.write_bytes(b"synthetic glyph identities for host tests")
            for language in LANGUAGES:
                with self.subTest(language=language):
                    source, fixture = synthetic_copy(language, copy, charmap)
                    output = host_run(renderer(source), input_data=fixture)
                    self.assertRegex(output, r"^[1-9][0-9]+ plans, peak [1-9][0-9]+$")


if __name__ == "__main__":
    unittest.main()
