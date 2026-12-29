"""In-place game-rule edits for a previously authenticated 1.3.6 Image."""
from pathlib import Path
import tempfile

from sgp12.blz import blz_comprimi_ottimo, blz_decomprimi, ndspy_decomprimi_sicuro
from sgp12.rom import bl_thumb, sha
from sgp131 import ui_compile

START, END = 0x023C9E00, 0x023CA600
SCENE, SIZE, PACKED = 0x022378C0, 226176, 161600
DIRECTORY = (12, SCENE, SIZE, 0, 0x0226EC08, 0x0226EC10, 12, 0x01000000 | PACKED)
RAW = '6c95f5d2db58ebb3da1463c6b12bc1e47e7267cd0ccd8cb7905bf2568afb729e'
ENCODED = '27ae58f35bb0ce6df5c6c68ef24fb8034901cc217ea133f9e28fd28b7afd4d8c'
PAYLOAD = '492aa4d999043e095e3f7958e3caef6ef0df2e89f5ea25ca1a3232e79dd7565e'
AFTER = '50ba9b687d3facf4eba4fe7283a9240950a531366fb3fce1ce06153d48e69d6d'
AFTER_PACKED = 'f43a0b300314c0a6bc856bf421388ada29875c8fd2d14c6728a9b79006ac574f'
ARM = (
    (0x02096160, 0x02074524, 'rules_starter'),
    (0x0207373C, 0x02073AE4, 'rules_trainer'),
    (0x02073846, 0x02073AE4, 'rules_trainer'),
    (0x0207393C, 0x02073AE4, 'rules_trainer'),
    (0x02073A5A, 0x02073AE4, 'rules_trainer'),
    (0x02090A86, 0x023D17D8, 'rules_scalar'),
    (0x0208FD9E, 0x023D1870, 'rules_canuse'),
    (0x023D259A, 0x023D02CE, 'rules_preview'),
    (0x023D2488, 0x023D0EDC, 'rules_confirm'),
    (0x023D28C8, 0x023D0324, 'rules_enroll'),
)
BATTLE = ((0x02246F18, 0x02074524, 'rules_caught'),
          (0x022463EA, 0x023D190C, 'rules_battle'))
ENTRIES = {
    'rules_starter': 0x023C9E91, 'rules_caught': 0x023C9E9B,
    'rules_trainer': 0x023C9F25, 'rules_battle': 0x023C9F31,
    'rules_scalar': 0x023C9F59, 'rules_canuse': 0x023C9F89,
    'rules_preview': 0x023C9FC9, 'rules_confirm': 0x023CA045,
    'rules_enroll': 0x023CA075,
}
# Check callers, frame layout, native stat rules and the complete training
# adapter including the preview and Day Care request layouts.
GUARDS = (
    (0x02096150, 0x22, 'e3c57de1f2117454d651e2a2ca1bf90c1f646fda6df01ef42a7e172b0475ae1c'),
    (0x02073604, 0x50E, 'c722a23939a978135a148a0e5de466a954995fb523abe34eb53c542932d88532'),
    (0x02051370, 0xB0, 'a7a7ebe1820012a7d516df56f2418b83e5add3ccd61fed2fc589fb954decaca6'),
    (0x020518D8, 0x22, '9e08f935723ebad70e30256a5889821f0bef7017508d58b5a7bd9fedf70d83e6'),
    (0x0206E250, 0x2F0, '71f4e7b2271362e6949767e63d9be5c3bf899df41970765834e27ea95ae78b47'),
    (0x0206EC40, 0x130, '4b8943a13c787634f1bb0422430b663a0a79e348ecf5f439e45fab93d3e38fdd'),
    (0x02074524, 0x48, 'b8cf769bfbcb2d79c76d65c41e085f9a016036687acb6b2e36a3da0d430d189b'),
    (0x0208FD9C, 8, 'dafdf207f8826d3040276209aee6ace72bc9df09a6edf2cbc9dc909be8045ea2'),
    (0x02090A84, 8, 'd873667b0f3e396cf6f7609d8fffcd9e8d684f561ef3972bd86edcd0d4ad26ba'),
    (0x023D0000, 0x2F00, 'edbf510fcc5d388a150435d0f8de7eea788b62884b63feb76febb614f0fa2324'),
)


def require(ok, message):
    if not ok:
        raise ValueError('game rules: ' + message)


def check_payload(code, symbols):
    require(0 < len(code) <= END-START and sha(code) == PAYLOAD, 'payload identity')
    require(symbols == ENTRIES and all(addr & 1 and START < addr < START+len(code)
            for addr in symbols.values()), 'exports')


def assemble(work):
    source = Path(__file__).resolve().with_suffix('.c')
    headers = ui_compile.SOURCE / 'features/training-native'
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        tmp = Path(tmp).resolve()
        compiler, _ = ui_compile._toolchain(tmp, successor=True)
        obj = tmp / 'game_rules.o'
        ui_compile._run([compiler, *ui_compile.FLAGS, '-I', str(headers),
                         '-c', str(source), '-o', str(obj)], tmp, {obj.name, 'game_rules.su'})
        loader = ui_compile.module(ui_compile.SOURCE / 'features/options/tools/carica_text.py',
                                   'rules_loader')
        code, symbols = loader.load_text(obj.read_bytes(), START, ENTRIES)
    entries = {name: symbols[name] for name in ENTRIES}
    check_payload(code, entries)
    return code, entries


def battle_scene(original, symbols):
    require(len(original) == SIZE and sha(original) == RAW, 'battle preimage')
    data = bytearray(original)
    for site, call, key in BATTLE:
        offset = site - SCENE
        require(data[offset:offset+4] == bl_thumb(site, call), key)
        data[offset:offset+4] = bl_thumb(site, symbols[key])
    require(sha(data) == AFTER, 'battle target')
    return bytes(data)


def edits(image, parts):
    """Own only the target call sites and overlay 12 body. FAT and y9 stay intact."""
    code, symbols = parts
    check_payload(code, symbols)
    require(image.arm(START, END-START) == bytes(END-START), 'occupied resident slot')
    for address, size, digest in GUARDS:
        require(sha(image.arm(address, size)) == digest, f'ARM9 preimage {address:08x}')
    changes = [('rules-runtime', image.offset(START, len(code)), code)]
    for site, call, key in ARM:
        require(image.arm(site, 4) == bl_thumb(site, call), key)
        changes.append((f'rules-{site:08x}', image.offset(site, 4), bl_thumb(site, symbols[key])))
    require(image.records[12] == DIRECTORY and len(image.file(12)) == PACKED and
            sha(image.file(12)) == ENCODED, 'battle directory or stream')
    scene = battle_scene(image.overlay(12), symbols)
    packed = blz_comprimi_ottimo(scene, bersaglio=PACKED)
    require(len(packed) == PACKED and sha(packed) == AFTER_PACKED and
            blz_decomprimi(packed, SIZE) == ndspy_decomprimi_sicuro(packed, SIZE) == scene,
            'battle overlay round trip')
    return changes + [('rules-battle', image.files[12][0], packed)]


def verify(image, parts):
    """Verify installed edits in an image that may also include other features."""
    code, symbols = parts
    check_payload(code, symbols)
    require(image.arm(START, len(code)) == code, 'resident readback')
    for site, _, name in ARM:
        require(image.arm(site, 4) == bl_thumb(site, symbols[name]), f'call {site:08x}')
    require(image.records[12] == DIRECTORY and sha(image.file(12)) == AFTER_PACKED and
            sha(image.overlay(12)) == AFTER, 'battle readback')
