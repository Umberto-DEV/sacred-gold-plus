"""Compile and install a checked replacement for Challenge overlay 54."""
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import struct
import tempfile
import zlib

from ndspy import _common, fnt
from ndspy.narc import NARC
from sgp12.rom import sha
from sgp131 import mechanics_stages, menu_patch, ui_compile as u, update
from sgp131.rules137 import pack_scene
from sgp131.rules137.challenge import MAN, INDEX, TARGETS
from sgp131.rules137.challenge.menu import rule_menu as menu
from sgp131.rules137.challenge.settings import variant
from sgp131.rules137.settings.footer import compact
from sgp131.rules137.settings.limited import internalize
from sgp131.ui_verify import Image

SOURCE = u.SOURCE
OVERLAY = 54
RAM_LIMIT = 65536
PACK_LIMIT = 60876
REFERENCE_CODE = "493a3bcc21ff8ac9689da6ddfe7c8eea3d6370ab60c9265adc122024f83d2753"
REFERENCE_PACKED = "8591bb413de51949570be1a073211c3e3647254b3c9885a2111e526b71f0799f"
NATIVE_PINS = (
    ("SysTask_CreateOnVBlankQueue / Destroy", 0x0200E320, 120,
     "06895588b3b12c0d5a7d333b6325e03b2726644238d3ce6cdbc3ff58f6629658"),
    ("PlaySE", 0x0200604C, 32, "450aa068194ad9eb69d59218414b67d48aa21f6d96fc11a3c7e06bda9301675b"),
    ("ReadFromNarcMemberByIdPair", 0x02007560, 22,
     "3304591b88f9a990fb8dddcd0f7b49b87ccd883faec808bb717f632be907d5b0"),
    ("DrawFrame2AroundWindow", 0x0200E948, 78,
     "797714c123cab0aa16c9d064d079c0962b34c8bca684f0a3eb04c745df114ce7"),
    ("DrawFrame1Tilemap", 0x0200E448, 310,
     "0ab1b8ba64b33a898c88d12e32ed29188daf9d076756e2c1b840b79a75320677"),
)
NARC_PINS = (
    ("a/0/7/2", 201, (
        (2, 552, "da3dc538c23de6748bbdb3fdf0dbabf04731aebefe31ea49f0696e238841bae1",
         40, 64, "6abc3d98ffc5bd56c396f6a70d3add18f5aed4d8d69d498f34da32b22ebb25f6"),
        (7, 4160, "21d59a8080b2dfc462c726ef5b7fba76a7c0cf71581abb254bbff2270e5a07d7",
         48, 4096, "35205f08b29cf154b486ce9884df9fba3a0c771f4dc9a389e4b9cbe50b8e0a4a"),
        (17, 2084, "822b409377b6da23fb75112915c097bff24aec9754b1e803d42aaf4008867334",
         36, 2048, "5ac260e2675e93219d40367538873b85bbe321742301e1f22bbc8b91239823d6"),
        (18, 484, "0b015284d12b75edc33a948ec5f32cc22c3d25dcdaff6009cf0d7bb55a0dc0a8",
         36, 448, "381aaae50689f060b39c04206dd2c02245c236aeaff011fcfb6ecddea82456a0"),
    )),
    ("a/0/3/8", 167, (
        (0, 352, "b8066f0a1ad3fa4659a458e4972843ae545c4952725a7f71e7d4e5769c50b2eb",
         48, 288, "11d1fb492011b5b5bf5ab2f4d9f68615eecc47d1952371addb25c03cbc2a4472"),
        (25, 552, "e79c4c14fc9757c145d436fed71189c2f055f314b71e5c03f6262c191f88e70a",
         40, 32, "3a51b51ef38f73e62a9a6f8316482199525e9c5aaea2f18d6933a8f812a9eb33"),
    )),
)
MODULE = struct.Struct("<24I")
DIRECTORY = struct.Struct("<8I")
CALLBACKS = struct.Struct("<3I")
require = u.require


@dataclass(frozen=True)
class Scene:
    code: bytes
    packed: bytes
    entries: tuple
    callbacks: tuple
    shiny: int
    end: int
    source: str
    stack: tuple

    def summary(self):
        return dict(
            code_sha256=sha(self.code), code_bytes=len(self.code),
            packed_sha256=sha(self.packed), packed_bytes=len(self.packed),
            ram_spare=RAM_LIMIT - len(self.code),
            packed_spare=PACK_LIMIT - len(self.packed),
            entries=list(self.entries), callbacks=list(self.callbacks),
            shiny=self.shiny, end=self.end, source_sha256=self.source,
            stack=list(self.stack),
        )

    def verify(self):
        require(0 < self.shiny < self.end <= len(self.code) <= RAM_LIMIT
                and self.shiny % 4 == 0 and len(self.code) == (self.end + 3) & ~3
                and not any(self.code[self.end:]), "scene length and alignment")
        require(0 < len(self.packed) <= PACK_LIMIT and len(self.packed) < len(self.code)
                and len(self.packed) % 4 == 0, "packed scene length")
        for group, lo, hi in (
            (self.entries, 0, self.shiny),
            (self.callbacks, update.ADDRESS + self.shiny, update.ADDRESS + self.end),
        ):
            require(len(group) == len(set(group)) == 3 and all(lo < a < hi and a & 1 for a in group),
                    "scene Thumb ABI")


def compile_environment(work):
    """Compile only the two dependencies that supply existing resident addresses."""
    u.check_sources()
    require(shutil.disk_usage(work).free >= u.FREE_SPACE_FLOOR + u.TRANSIENT_RESERVE,
            "compiler scratch disk budget")
    _, symbols = menu.assemble(work)
    defines = {
        "SGP_PHYSICAL_SLOT_ADDR": 0x023D7210, "SGP_PHYSICAL_SYSTEM_ADDR": 0x021D110C,
        "SGP_PHYSICAL_KEYINPUT_ADDR": 0x04000130, "SGP_PHYSICAL_SHARED_ADDR": 0x027FFFA8,
        "SGP_PHYSICAL_MAPPING_ADDR": 0x0201A5E9, "SGP_PHYSICAL_LID_ADDR": 0x0200110D,
    }
    with tempfile.TemporaryDirectory(dir=work) as folder:
        physical = u._compile(Path(folder), "physical", ["ui-native/physical.c"],
                              0x023D6E10, 1024, defines, successor=True)
    physical = physical["symbols"]
    defines = {
        "UI_SCENE_WORK_CALLS": update.CONFIG["scene_work_calls"],
        "UI_SCENE_GLYPH_BUDGET": update.CONFIG["scene_glyph_budget"],
        "UI_SCENE_LAST_START_LINE": update.CONFIG["scene_last_start_line"],
        "SGP_UI_SCENE_PHYSICAL_CONSUME": physical["physical_consume"],
        "SGP_UI_SCENE_PHYSICAL_ACK": physical["physical_ack_suspend"],
        "SGP_UI_COMPACT_HEAP": 1,
    }
    return symbols["rules_text"], defines


def compile_scene(work, source, defines):
    u.check_sources()
    profile = variant.PROFILE
    profile_pin = sha(profile.read_bytes())
    with tempfile.TemporaryDirectory(dir=work) as folder:
        tmp = Path(folder).resolve()
        compiler, _ = u._toolchain(tmp, successor=True)
        src = tmp / "scene.c"
        src.write_text(source)
        preprocessed = tmp / "local.c"
        args = [compiler, *u.FLAGS, *[f"-D{k}={v}" for k, v in sorted(defines.items())],
                "-MMD", "-MF", "-", "-MT", "scene.o", "-E", "-P", str(src), "-o", str(preprocessed)]
        lines = u._run(args, tmp, {"scene.c", "local.c"}).replace("\\\n", "").splitlines()
        require(len(lines) == 1, "scene dependency output")
        deps = lines[0].split()
        require(deps[:2] == ["scene.o:", str(src)] and str(profile) in deps,
                "scene dependency source and profile")
        for dep in deps[2:]:
            path = Path(dep).resolve()
            expected = profile_pin if path == profile else u.SOURCE_PINS.get(str(path.relative_to(SOURCE)))
            require(expected == sha(path.read_bytes()), "changed scene dependency")
        preprocessed.write_text(compact(internalize(preprocessed.read_text())))
        obj = tmp / "scene.o"
        u._run([compiler, *u.FLAGS, "-fno-inline-functions", "-c", str(preprocessed), "-o", str(obj)],
               tmp, {"scene.c", "local.c", "scene.o", "scene.su"})
        loader = u.module(SOURCE / "features/options/tools/carica_text.py", "loader_option_scene")
        code, addresses = loader.load_text(obj.read_bytes(), update.ADDRESS)
        code += bytes(-len(code) % 4)
        shiny = len(code)
        require(0 < shiny < RAM_LIMIT, "scene alone exceeds RAM budget")
        suffix = u._compile(tmp, "shiny", ["shiny/ui_transaction.c"], update.ADDRESS + shiny,
                            RAM_LIMIT - shiny, {"SGP_SETTINGS_UI_SUCCESSOR": 1,
                            "SGP_SETTINGS_UI_FINAL_CHECK": addresses["settings_final_check"]},
                            successor=True)
        code += suffix["data"]
        end = len(code)
        code += bytes(-end % 4)
        stack = tuple(line.split(":")[-1] for line in (tmp / "scene.su").read_text().splitlines()
                      if any(k in line for k in ("settings_render_build", "rule_",
                                                 "settings_apply", "settings_final_check")))
        require(src.read_text() == source, "scene changed during compilation")
    u.check_sources()
    result = Scene(code, pack_scene(code, PACK_LIMIT),
                   tuple(addresses[f"ui_scene_{name}"] - update.ADDRESS for name in ("init", "main", "exit")),
                   tuple(suffix["symbols"][f"sgp_shiny_ui_{name}"] for name in ("peek", "prepare", "commit")),
                   shiny, end, sha(source.encode()), stack)
    result.verify()
    return result


def reference(work, text, defines):
    scene = compile_scene(work, variant.scene_source(u.SCENE_UNITS, text), defines)
    require(sha(scene.code) == REFERENCE_CODE and sha(scene.packed) == REFERENCE_PACKED,
            "E2 reference compilation drift")
    return scene


def authenticate(data, language):
    manifest = INDEX.read_bytes()
    require(sha(manifest) == MAN, "unknown E2 size manifest")
    require(language in TARGETS and len(data) == json.loads(manifest)["targets"][language]["bytes"]
            and sha(data) == TARGETS[language], f"expected exact E2 {language}")
    return Image(data)


def verify_native(image):
    for name, address, length, pin in NATIVE_PINS:
        require(sha(image.arm(address, length)) == pin, name + " preimage")


def verify_resources(image):
    names = fnt.load(image.chunk(image.fnt, image.fnt_bytes))
    for path, number, members in NARC_PINS:
        require(names.idOf(path) == number, path + " FNT identity")
        files = NARC(image.file(number)).files
        for index, length, pin, start, count, region_pin in members:
            require(0 <= index < len(files), f"{path} member {index} missing")
            data = files[index]
            require(len(data) == length and sha(data) == pin, f"{path} member {index} identity")
            require(0 <= start < start + count <= length and sha(data[start:start + count]) == region_pin,
                    f"{path} member {index} slice")


def scene_edits(image, scene):
    """Describe the five physical spans owned by Options 54."""
    base, size = update.ADDRESS, len(scene.code)
    start, _ = image.files[OVERLAY]
    end = start + len(scene.packed)
    require(end <= start + PACK_LIMIT and
            all(n == OVERLAY or b <= start or a >= end for n, (a, b) in enumerate(image.files)),
            "compressed scene would overlap another file")
    word = 0x01000000 | len(scene.packed)
    record = DIRECTORY.pack(OVERLAY, base, size, 0, base + size, base + size, OVERLAY, word)
    y9 = bytearray(image.chunk(image.y9, image.y9_bytes))
    y9[OVERLAY * DIRECTORY.size:(OVERLAY + 1) * DIRECTORY.size] = record
    seed = MODULE.pack(0x314D4955, 2, 0, 0, OVERLAY, OVERLAY, base, size, 0,
                       base + size, base + size, word, zlib.crc32(scene.code), *scene.entries,
                       zlib.crc32(scene.packed), zlib.crc32(y9), image.y9, image.y9_bytes,
                       len(image.raw), start, end, len(image.records))
    return [
        ("scene54", start, scene.packed),
        ("fat54", image.fat + OVERLAY * 8, struct.pack("<II", start, end)),
        ("y9-54", image.y9 + OVERLAY * DIRECTORY.size, record),
        ("seed", image.offset(update.MODULE, MODULE.size), seed),
        ("shiny", image.offset(update.SHINY, CALLBACKS.size), CALLBACKS.pack(*scene.callbacks)),
    ]


def changed_edits(image, edits):
    return [entry for entry in edits if image.chunk(entry[1], len(entry[2])) != entry[2]]


def verify_scene(image, scene):
    require(image.overlay(OVERLAY) == scene.code and not changed_edits(image, scene_edits(image, scene)),
            "overlay, FAT, y9, seed, or Shiny callbacks differ")
    mechanics_stages.check_ui_seeds(image.raw)


def apply(data, language, old, new):
    image = authenticate(data, language)
    old.verify()
    new.verify()
    verify_scene(image, old)
    verify_native(image)
    verify_resources(image)
    update.read_labels(image, "1.3.7")
    lengths = (len(NARC(image.file(167)).files[51]), len(NARC(image.file(156)).files[829]))
    heap, _ = update.heap_space(*lengths)
    require(heap + 6208 - 5652 + 256 - 416 >= 8192, "settings heap budget")

    changes = menu_patch.ordered(data, changed_edits(image, scene_edits(image, new)))
    out = menu_patch.apply(data, changes)
    menu_patch.readback(data, out, changes)
    reverse = [(tag, pos, image.chunk(pos, len(value))) for tag, pos, value in changes]
    require(menu_patch.apply(out, reverse) == data, "exact reverse edits")
    after = Image(out)
    verify_scene(after, new)
    require(all(after.files[n] == pair for n, pair in enumerate(image.files) if n != OVERLAY)
            and all(after.records[n] == record for n, record in enumerate(image.records) if n != OVERLAY)
            and out[:0x200] == data[:0x200]
            and struct.unpack_from("<H", out, 0x15E)[0] == _common.crc16(out[:0x15E]),
            "foreign file extent, overlay records or header changed")
    update.read_labels(after, "1.3.7")
    return out, [{"name": tag, "offset": pos, "bytes": len(value)}
                 for tag, pos, value in changes]
