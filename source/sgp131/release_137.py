"""Build all five 1.3.7 editions from the published 1.3.6 games."""
import argparse
from contextlib import nullcontext
import json
import os
from pathlib import Path
import struct
import tempfile

from ndspy import fnt
from ndspy.narc import NARC
from distribution.release_series import R1
from sgp12.rom import bl_thumb, sha
from . import archives, guide_content, reusable_tm, ui_verify, update
from . import release_134 as common, release_136 as previous

BASE = previous.VERSION
VERSION = R1[R1.index(BASE)+1] if R1[-1] != BASE else None
LANGUAGES = common.LANGUAGES
TM_CALL = 0x020825B4
TM_ENTRY = 0x023C8F6C
MIRA_PREIMAGE = 'b2570f3e37fd9f3dcbcb2b102f9c2fae2b1db2c1a41a54a755931cf2025cb4d7'
MIRA_POSTIMAGE = 'c8a32191c9ce3bf13268ca53f24e5b729bf86d6008675b838ee95b63f3799321'
require = update.require


def _check_labels(image, version):
    require(VERSION == '1.3.7', 'successor not admitted')
    update.read_labels(image, version)
    before, after = update.label(BASE), update.label(VERSION)
    widths = NARC(image.file(145)).files[0][0x7F50:]
    glyphs = zip(struct.unpack('<7H', before)[:-1], struct.unpack('<7H', after)[:-1])
    require(len(widths) == 509 and all(widths[a-1] == widths[b-1] > 0 for a, b in glyphs),
            'version glyph advances')
    return before, after


def labels(image, language):
    before, after = _check_labels(image, BASE)
    graphics = update.identity.container.membri(image.raw)[15][0]
    address = update.onboarding.ADDRESS
    bank = image.arm(address, update.onboarding.SIZE)
    return [('title', graphics+848, update.tiles(VERSION)),
            ('continue', image.offset(address, len(bank)), common.onboarding_bank(bank, before, after)),
            *common._settings_edits(image, language, before, after)]


def _route_47_edits(image):
    """Keep the original battle behind the bridge height and Rocket presence checks."""
    names = fnt.load(image.chunk(image.fnt, image.fnt_bytes))
    require(names.idOf('a/0/1/2') == 141, 'script archive ID')
    spans, _, payload, base = archives._geometry(image.file(141))
    archives._check_layout(spans, payload)
    require(len(spans) == 965, 'script archive count')
    first, last = spans[260]
    script = payload[first:last]
    require(len(script) == 0x8E1 and sha(script) == MIRA_PREIMAGE, 'Mira preimage')
    # Export 7 reads XYZ, compares the height, jumps to the battle on equality or ends.
    require(28 + struct.unpack_from('<i', script, 24)[0] == 0x8CA and
            struct.unpack('<8HBiH', script[0x8CA:]) == (
                685, 0x8004, 0x8005, 0x8006, 17, 0x8005, 0, 28, 1, 0x1BF-0x8DF, 2),
            'Mira guard entry')
    # Export 10 has two identical tails. Its clear-flag path can still skip FacePlayer
    # by jumping directly to the shared PlayCry. Only this branch owned the second tail.
    require(40 + struct.unpack_from('<i', script, 36)[0] == 0x368 and
            struct.unpack_from('<6HBiH', script, 0x368) == (73, 1500, 96, 32, 0x3FE6, 28, 0, 0x7AA-0x379, 104)
            and script[0x37B:0x38E] == script[0x7AA:0x7BD]
            and struct.unpack_from('<3H', script, 0x7A4) == (219, 97, 2)
            and struct.unpack_from('<H', script, 0x7BB) == (2,), 'Mira guard space')

    # At (141,397) the player object's Y is 20. GetPlayerXYZ writes half to 0x8005.
    # On a match, CheckFlag 3FE6 enters the original battle only if the Rockets
    # are still present. Otherwise it falls through to the existing End at 0x7BB.
    # Both retargeted jumps keep their original upper halfwords (0000 and FFFF).
    offset = image.files[141][0] + base + first
    return [('alakazam-cry', offset+0x375, struct.pack('<h', 0x37B-0x379)),
            ('mira-rockets', offset+0x7B0, struct.pack('<3HBi', 32, 0x3FE6, 28, 0, 0x1BF-0x7BB)),
            ('mira-height', offset+0x8D6, b'\x0a'),
            ('mira-branch', offset+0x8DB, struct.pack('<h', 0x7B0-0x8DF))]


def edits(image, language):
    """Plan the shared changes before the native extensions finalize the overlay table."""
    labels_plan = labels(image, language)
    route = _route_47_edits(image)
    changes = previous.finalize(image, labels_plan + route)
    expected = {'title', 'continue', 'plus-settings-version', 'plus-settings-member-crc',
                'alakazam-cry', 'mira-rockets', 'mira-height', 'mira-branch'}
    require(len(changes) == len(expected) and {name for name, _, _ in changes} == expected
            and all(row in changes for row in labels_plan + route), 'unexpected edit set')
    return changes


def check_tm(image):
    """Only the call taking one item may differ in the teaching routine."""
    start = reusable_tm.LEARN
    code = bytearray(image.arm(start, reusable_tm.SIZE))
    pos = TM_CALL - start
    require(code[pos:pos+4] == bl_thumb(TM_CALL, TM_ENTRY), 'installed TM call')
    code[pos:pos+4] = bl_thumb(TM_CALL, 0x02078434)
    require(sha(code) == reusable_tm.PREIMAGE and
            image.arm(start + len(code), 4) == struct.pack('<I', 0x654), 'installed TM routine')


def check_dispatch(before, after):
    """Preserve the exact four HF02 entry points and their complete resident payload."""
    from sgp13 import event_flags as hf
    for site, size in ((hf.GETTER, 8), (hf.VAR_GET, 8), (hf.SET_VAR, 8),
                       (hf.LOAD, 8), (hf.BASE, hf.SIZE)):
        require(before.arm(site, size) == after.arm(site, size), f'HF02 changed at {site:#x}')


# Independently check the entire language-specific extension at readback.
# This includes the code, alignment gaps, option text and initial session state.
PACE_PAYLOADS = {
    'EN': 'a13e2e516c3aff1b7d3f639d381ee164b6a94b3659d2d3878d4a19d77418cdf7',
    'IT': 'fea852b86856d58369c976304453cd9d817c0fd2f739687c402d2963dee15591',
    'FR': 'd2bae7dab75863c1197fea57bc671d4fe1d0de61b3294612c7c9806002b87900',
    'ES': '0eefd75949c92b7dd1ef02431a4d7148da61f7e8c4232d22211eeca268d9c52c',
    'DE': '295de247b9a45712dd1dc426b35a3d7ee132a7b64b48befb7f4d88ccd628a43e',
}


def check_field_owner(before, after, language):
    start = 0x023CE900
    old = before.arm(start, 4096)
    new = after.arm(start, 4096)
    require(old[:2048] == new[:2048] and old[2048:] == bytes(2048), 'shiny search owner')
    require(sha(new[2048:]) == PACE_PAYLOADS.get(language) and new[-256:] == bytes(256),
            'field pace payload')


def _install_rules(before, language, changes, *, charmap):
    from . import rules137
    return rules137.compose(before, language, changes, charmap=charmap)


def compose_base(before, language, *, charmap):
    """Produce the intermediate image consumed by the Challenge stage."""
    common._authenticate(before, language, BASE)
    image = ui_verify.Image(before)
    previous.check_menus(image, language)
    changes = edits(image, language)
    require(sha(charmap.read_bytes()) == guide_content.CHARMAP_SHA256, 'charmap identity')
    require(sha(image.arm(reusable_tm.LEARN, reusable_tm.SIZE)) == reusable_tm.PREIMAGE and
            image.arm(0x020825D4, 4) == struct.pack('<I', 0x654), 'TM preimage')
    after = _install_rules(before, language, tuple(changes), charmap=charmap)
    require(isinstance(after, bytes) and len(before) <= len(after) <= 0x20000000, 'candidate size')
    for name, offset, data in changes:
        require(after[offset:offset+len(data)] == data, 'common edit readback ' + name)
    result = ui_verify.Image(after)
    _check_labels(result, VERSION)
    check_tm(result)
    check_dispatch(image, result)
    check_field_owner(image, result, language)
    require(sha(NARC(result.file(141)).files[260]) == MIRA_POSTIMAGE, 'installed Mira script')
    return after


def compose(before, language, *, charmap):
    """Run the full recipe through first-time setup and the Summary Guide."""
    from .rules137 import first, options_hg, summary
    settings = options_hg.build(before, language, charmap)
    setup = first.apply(settings, language, charmap)
    after = summary.apply(setup, language, charmap)
    image = ui_verify.Image(after)
    _check_labels(image, VERSION)
    check_tm(image)
    require(sha(NARC(image.file(141)).files[260]) == MIRA_POSTIMAGE, 'installed Mira script')
    return after


def build(inputs, output, *, charmap, verify_only=False, base_only=False):
    """Authenticate all inputs before staging. Verification never writes to the candidate."""
    require(VERSION == '1.3.7', 'successor not admitted')
    require(sha(charmap.read_bytes()) == guide_content.CHARMAP_SHA256, 'charmap identity')
    require(not output.is_symlink() and (output.is_dir() if verify_only else not output.exists()),
            'candidate output directory')
    manifest = common.DISTRIBUTION / f'game-{VERSION}.json'
    recipe = compose
    if base_only:
        from .rules137 import challenge
        manifest = challenge.INDEX
        require(sha(manifest.read_bytes()) == challenge.MAN, 'unexpected 1.3.7 input manifest')
        recipe = compose_base
    for lang in LANGUAGES:
        common._authenticate((inputs / f'{lang}.nds').read_bytes(), lang, BASE)
    workspace = nullcontext(output) if verify_only else tempfile.TemporaryDirectory(dir=output.parent)
    with workspace as tmp:
        stage = Path(tmp)
        targets = {}
        for lang in LANGUAGES:
            name = lang + '.nds'
            after = recipe((inputs / name).read_bytes(), lang, charmap=charmap)
            targets[lang] = dict(name=f'Sacred Gold Plus {VERSION} {lang}.nds',
                                 sha256=sha(after), bytes=len(after))
            if not verify_only:
                (stage / name).write_bytes(after)
            require((stage / name).read_bytes() == after, lang + ' disk readback')
            del after
        contract = dict(schema=1, version=VERSION, status='candidate-static-validated', targets=targets)
        if manifest.exists() or verify_only:
            require(json.loads(manifest.read_text()) == contract, 'game contract mismatch')
        if not verify_only:
            (stage / manifest.name).write_text(json.dumps(contract, indent=2)+'\n')
        require(json.loads((stage / manifest.name).read_text()) == contract, 'output contract mismatch')
        if not verify_only:
            os.rename(stage, output)
        return contract


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build', 'verify'))
    parser.add_argument('inputs', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--charmap', required=True, type=Path)
    parser.add_argument('--base-only', action='store_true',
                        help='reproduce only the intermediate inputs for the Challenge stage')
    args = parser.parse_args(argv)
    try:
        result = build(args.inputs, args.output, charmap=args.charmap,
                       verify_only=args.action == 'verify', base_only=args.base_only)
    except (ValueError, OSError) as exc:
        parser.exit(1, str(exc)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
