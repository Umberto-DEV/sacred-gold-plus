"""Rebuild the Options scene for the authenticated 1.3.7 Challenge game."""
from pathlib import Path
from tempfile import TemporaryDirectory

from sgp12.rom import sha
from sgp131 import guide_content, release_137
from sgp131.rules137 import challenge
from sgp131.rules137.challenge.__main__ import previous

from . import box_pc, guide_labels, installer, npc_always
from .scena import scene_source


# Authenticate each stage before changing a different part of the cartridge.
OPTION_TARGETS = {
    "DE": "74711e31821f17dc253c351681c308d32b2d47f3be178ff2c56d3a4467204222",
    "EN": "428f2b12249523e4339f627920f6e1634853212d49a1652cb7949643d273dafa",
    "ES": "b89a9000743012ae295c3a433cfa6c898c9add3f443ab2751aea7bacdbe85181",
    "FR": "aab57b7386fee77bb2db67772322e804c687718d01e346db198c63d804b5d63f",
    "IT": "4002e1a1750179b3f0b8f71081b33486d7d5191ac5a8d94e857a093b36f5026d",
}
CURSOR_TARGETS = {
    **guide_labels.BASE_PINS,
    "FR": "18b8a460408afd8f000f6d8fd72c2e48f6805e2c50a4b2786c67d54371a7896c",
    "IT": "d229372fecf0a02cd7f32a24f35b134e65d05089bacfd5a7f5f2030d926a6d80",
}
LOCALIZED_TARGETS = {
    **CURSOR_TARGETS,
    "DE": "8dd08920a1c94729f87b5c1ddc2abdd67dd587f3772affc06608b675cab0cc0d",
    "EN": "64008708e6da118631c3b2df09b299b789edac9884bc5a374fa798e8c906b4a1",
    "ES": "07405455cdf745f22e6660aca4f05818a0cbcfdfdcf1aaa569d5fd9202bef1db",
}
TARGETS = {
    "DE": "5f60a9a0f1e5fa844b9635be71bbc575621d63381e0baa1d363de705057345db",
    "EN": "117a12e35e6f7df067aa7241a77d297c4ab44a7218e549b51901a2e6f9c25591",
    "ES": "fd5fd16e9e2c1cb9767cb2fb3dbf97ecb2625cb70634a234602b7f2ab39f54d5",
    "FR": "fcce166d4043b3737da6ca98a8a6377be9a1b14af7d6aa9dd56c50899cef6508",
    "IT": "eb37595faaf8ce5fb055d99d00bd47b067e8e6f7532ecb43139ba3252319e792",
}


def build(base, language, charmap, *, battle_cxx17=False):
    """Build from the published 1.3.6 locale and authenticate the E2 preimage."""
    installer.require(language in challenge.TARGETS, "unsupported language")
    charmap = Path(charmap)
    installer.require(sha(charmap.read_bytes()) == guide_content.CHARMAP_SHA256, "character map")
    row = previous(language)
    installer.require(len(base) == row["bytes"] and sha(base) == row["sha256"],
                      "expected exact 1.3.6 base for " + language)
    d = release_137.compose_base(base, language, charmap=charmap)
    shared = challenge.fixed(battle_cxx17=battle_cxx17)
    e2 = challenge.build(d, language, charmap, parts=shared)
    del d
    with TemporaryDirectory() as work:
        text, defines = installer.compile_environment(work)
        installer.require(text == shared.entries["rules_text"], "resident text callback")
        old = installer.reference(work, text, defines)
        generated = scene_source(installer.u.SCENE_UNITS, text, language=language, charmap=charmap)
        new = installer.compile_scene(work, generated, defines)
    out, _ = installer.apply(e2, language, old, new)
    out = box_pc.apply(out, language, OPTION_TARGETS[language], early=True, tray=True)
    if language in guide_labels.BASE_PINS:
        # The localizer checks the complete cursor-stage preimage before editing.
        out = guide_labels.localize(out, language, charmap)
    installer.require(sha(out) == LOCALIZED_TARGETS[language], "localized PC image")
    out = npc_always.apply(out)
    installer.require(len(out) == len(e2) and sha(out) == TARGETS[language],
                      "Options, Guide and PC target mismatch for " + language)
    guide_labels.verify_layout(out, language, charmap)
    return out
