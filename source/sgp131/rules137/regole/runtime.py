"""Conditional TM consumption and training guard on the authenticated 1.3.6 base."""
from pathlib import Path
import tempfile

from sgp12.rom import bl_thumb, sha
from sgp131 import reusable_tm, ui_compile, ui_verify
from . import game_rules as iv

HERE = Path(__file__).resolve().parent
require = iv.require
START, END = 0x023C8E20, 0x023C8FC0
SITE, TAKE = 0x020825B4, 0x02078434
# 1.3.6 includes both compact calls from bag_pockets.SITES.
TAKE_HASH = 'ffac223c726327ee823b90b7b1821f298daa1d242a5bf1b37dd399f175fdb473'
TAIL_SHA='5cae22d90c30d9182221131cffd8a1099cbcca2c26797d39b88e37fff02237c5'
EXPORTS = ('rules_ev_guard', 'rules_take')


def check_tail(code, symbols):
    require(0 < len(code) <= END - START and len(code) % 2 == 0, 'resident size')
    require(set(symbols) == set(EXPORTS) and symbols['rules_ev_guard'] == START + 1,
            'guard ABI')
    entry = symbols['rules_take']
    require(entry & 1 and START + 1 < entry < START + len(code), 'take ABI')


def assemble(work, *, report=None):
    previous = iv.assemble(work)
    require(iv.START + len(previous[0]) <= 0x023CA0A4, 'IV overlap')
    headers = ui_compile.SOURCE / 'features/training-native'
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        tmp = Path(tmp).resolve()
        compiler, _ = ui_compile._toolchain(tmp, successor=True)
        obj = tmp / 'runtime.o'
        ui_compile._run([compiler, *ui_compile.FLAGS, '-I', str(headers),
                         '-c', str(HERE / 'runtime.c'), '-o', str(obj)],
                        tmp, {obj.name, 'runtime.su'})
        if report:
            report((tmp / 'runtime.su').read_text().strip())
        loader = ui_compile.module(ui_compile.SOURCE / 'features/options/tools/carica_text.py',
                                   'rules_loader')
        code, symbols = loader.load_text(obj.read_bytes(), START, EXPORTS)
    tail = code, {key: symbols[key] for key in EXPORTS}
    check_tail(*tail)
    require(sha(code)==TAIL_SHA,"rules object")
    return previous, tail


def _check_tm(image, entry, installed):
    require(entry & 1 and START + 1 < entry < END, 'take target range')
    start = reusable_tm.LEARN
    code = bytearray(image.arm(start, reusable_tm.SIZE))
    pos = SITE - start
    target = entry - 1 if installed else TAKE
    require(ui_verify._branch(SITE, code[pos:pos+4]) == target, 'TM destination')
    code[pos:pos+4] = bl_thumb(SITE, TAKE)
    require(sha(code) == reusable_tm.PREIMAGE and
            image.arm(start + len(code), 4) == (0x654).to_bytes(4, 'little'),
            'PartyMenu_LearnMoveToSlot')
    require(sha(image.arm(TAKE, 144)) == TAKE_HASH, 'Bag_TakeItem')


def tm_edit(image, entry):
    _check_tm(image, entry, False)
    return 'rules-tm-call', image.offset(SITE, 4), bl_thumb(SITE, entry)


def verify_tm(image, entry):
    _check_tm(image, entry, True)


def edits(image, parts):
    previous, (code, symbols) = parts
    check_tail(code, symbols)
    require(sha(code)==TAIL_SHA and symbols["rules_take"]==0x023C8F6D, "rules object")
    require(iv.START + len(previous[0]) <= 0x023CA0A4, 'IV overlap')
    call = tm_edit(image, symbols['rules_take'])
    require(sha(image.arm(0x023C8100,4096))=='269860a566478155f068fabf625af822b2f2308b944d8cba6e8b6f1df824519d'
            and not any(image.arm(START,END-START)), 'shiny.core owner')
    return iv.edits(image, previous) + [('rules-tail', image.offset(START, len(code)), code), call]


def verify(image, parts):
    previous, (code, symbols) = parts
    check_tail(code, symbols)
    require(sha(code)==TAIL_SHA and symbols["rules_take"]==0x023C8F6D, "rules object")
    iv.verify(image, previous)
    require(image.arm(START, len(code)) == code, 'resident tail readback')
    verify_tm(image, symbols['rules_take'])
