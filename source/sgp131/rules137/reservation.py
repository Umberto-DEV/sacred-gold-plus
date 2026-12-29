"""Guard the two game-rule halfwords in SaveVarsFlags (+0x2b8).

Keep the field, event and Frontier programs byte-identical except for the
reviewed Route 47 edit. Pin the native array and indirect access paths too.
These checks do not prove the absence of arbitrary computed addresses.
"""
import json
import struct

from ndspy import fnt

from sgp12.rom import bl_decode, sha
from sgp13 import event_flags as hf
from sgp131 import archives, guide_content


ARCHIVES = (('a/0/1/2', 141, 965), ('a/0/3/2', 161, 491), ('a/1/8/2', 311, 11))
PINS = {
    141: '8266a5d718be19b5c5058404ac7c3602189ced91146d47bbd2842c6d45d4bdf5',
    161: '8633158e9f0168e1bb178b8d97f3f9d6564b7eeda1fceff5aacd344f26232e08',
    311: '441763c4a5338f5f82f35f17eba7cdf5344eef3e20c3a17a01578f4cd28376dd',
}
SCRIPT_131 = guide_content.SCRIPT_PINS[131]
MIRA = 'c8a32191c9ce3bf13268ca53f24e5b729bf86d6008675b838ee95b63f3799321'


def _without_mira(raw, start, member):
    if len(member) != 0x8e1 or sha(member) != MIRA:
        raise ValueError('rules: unrecognized Mira script')
    # Restore the duplicated tail from the first PlayCry, then both branches.
    original = bytearray(raw)
    original[start+0x7b0:start+0x7bb] = member[0x381:0x38c]
    struct.pack_into('<H', original, start+0x375, 0x7aa - 0x379)
    original[start+0x8d6] = 0
    struct.pack_into('<h', original, start+0x8db, 0x1bf - 0x8df)
    return original


def _archives(image):
    names = fnt.load(image.chunk(image.fnt, image.fnt_bytes))
    rows = []
    total = 0
    for path, number, count in ARCHIVES:
        if names.idOf(path) != number:
            raise ValueError('rules: archive ID ' + path)
        raw = image.file(number)
        spans, _, payload, base = archives._geometry(raw)
        if len(spans) != count:
            raise ValueError('rules: archive count ' + path)
        total += len(spans)
        members = [payload[a:b] for a, b in spans]
        for i, member in enumerate(members):
            if b'\x5cA' in member or b'\x5dA' in member:
                raise ValueError(f'rules variable reservation: {path}:{i}')
            for pos in range(len(member) - 1):
                value = member[pos] | member[pos+1] << 8
                if value in hf.FAMILY_IDS:
                    rows.append((path, i, pos, value))
        hf.guard_archive_members(path, members)
        if number == 141:
            if sha(members[131]) != SCRIPT_131:
                raise ValueError('rules: script 131')
            if sha(raw) != PINS[141]:
                raw = _without_mira(raw, base + spans[260][0], members[260])
        if sha(raw) != PINS[number]:
            raise ValueError('rules: archive digest ' + path)
    if sha(json.dumps(rows, separators=(',', ':')).encode()) != hf.FAMILY_CENSUS_SHA256:
        raise ValueError('rules: HF02 family census')
    return total


def _native(image):
    # All five languages inherit these same ARM9 functions.
    guards = json.loads((hf.ROOT / 'features/event-flags/native-guards.json').read_text())['EN']
    for site in (hf.GETTER, hf.VAR_GET, hf.SET_VAR):
        hook = image.arm(site, 8)
        target = bl_decode(site + 2, hook[2:6])
        if not (target and hf.BASE <= target < hf.TRAMPOLINE and hook == hf.entry_hook(site, target)):
            raise ValueError(f'rules: HF02 dispatch {site:#x}')
    for site in (0x020272c8, hf.GET_VAR_POINTER, 0x02040438, 0x020503b8):
        pin = guards['arm9'][hex(site)]
        native = bytearray(image.arm(site, pin['bytes']))
        if site == 0x020503b8:
            # Recover the displaced flag prologue to check the original span
            # including Save_VarsFlags_GetVarAddr at 0x020504a4.
            off = hf.GETTER - site
            native[off:off+8] = image.arm(hf.TRAMPOLINE, 8)
        if sha(native) != pin['sha256']:
            raise ValueError(f'rules: native access {site:#x}')


def check(image):
    _native(image)
    return _archives(image)
