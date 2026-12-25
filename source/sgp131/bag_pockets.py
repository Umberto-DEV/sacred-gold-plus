"""Historical pocket code and shared checks for the three native call sites."""
import struct

from sgp12.rom import bl_thumb, sha
from . import bag_battle, overworld, ui_compile


START = 0x023DCD30
COMPACT, SORT = 0x020785A0, 0x020785EC
SOURCE = 'capacita-borsa/pockets.S'
SOURCE_SHA = 'a7cfba2e22f57aa87322fb3902e3330853fd0191e9fe0d14e7e2815d45636b7d'
CALLERS = '1036d7a2611f57a55f0b84d979e87012484219c4e49a31aab4c42e2473533741'
NATIVE = '5815d3b3866bcf3e744afc8d4cc1e6bdd038e10e8615d156852db93f267e739d'
SITES = ((0x020783D6, SORT, 'sort'), (0x02078474, COMPACT, 'compact'),
         (0x020784A8, COMPACT, 'compact'))


def require(ok, message):
    if not ok:
        raise ValueError('pockets: ' + message)


def compile_pockets(directory):
    source = ui_compile.SOURCE / 'features' / SOURCE
    require(sha(source.read_bytes()) == SOURCE_SHA, 'assembly identity')
    code, symbols = overworld.assemble(directory, SOURCE, START, ('compact', 'sort'))
    require(sha(source.read_bytes()) == SOURCE_SHA and len(code) <= 256
            and symbols['compact'] == START+1 and symbols['sort'] & 1
            and START < symbols['sort'] < START+len(code)-8
            and code[-8:] == struct.pack('<II', COMPACT|1, SORT|1), 'assembly layout')
    return code, symbols


def _inspect(image, compiled, installed):
    code, symbols = compiled
    require(sha(image.arm(bag_battle.CAP,3584)) == bag_battle.CAP_SHA and
            bag_battle.ADD_GUARD+len(bag_battle.ADD_CODE) <= START
            and START+len(code) <= 0x023DD700
            and image.arm(START,len(code)) == (code if installed else bytes(len(code))),
            'capacity code or tail')
    require(sha(image.arm(0x0207857C,0xC8)) == NATIVE, 'native swaps and fallback')
    changes = [('pocket-order',image.offset(START,len(code)),code)]
    first = SITES[0][0]
    callers = bytearray(image.arm(first,0xDA))
    for site, dest, entry in SITES:
        at = site-first
        old, new = bl_thumb(site,dest), bl_thumb(site,symbols[entry])
        require(callers[at:at+4] == (new if installed else old), f'call at {site:#x}')
        callers[at:at+4] = old
        changes.append((f'{entry}-{site:08x}',image.offset(site,4),new))
    require(sha(callers) == CALLERS, 'add or removal caller')
    return changes


def edits(image, compiled):
    return _inspect(image, compiled, False)


def verify(image, compiled):
    _inspect(image, compiled, True)
