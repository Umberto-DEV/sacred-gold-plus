"""Discard a pending wild result when its BattleSetup is freed without a battle.

Fishing generates the opponent before the reel window. A missed bite deletes
the setup directly. A completed wild battle calls sgp_shiny_outcome first,
including on loss, so its later deletion finds no pending result.
"""
import struct

from sgp12.rom import bl_decode, bl_thumb, sha


DELETE = 0x02051BF8
DELETE_SHA = '83128d6c831f2586422df236badebe327aab1f5b35fd6415da1ec0dbd9882a9a'
NATIVE = 0x023C9100
NATIVE_SHA = '7f8a30027bc3db2faa10fefc020e1b591f4c8499c1581e33b1086863026ce575'
SLOT = NATIVE + 8192 - 32  # last unused words before the Shiny ABI at 023CB100
BRANCH = bl_thumb(DELETE + 2, SLOT | 1)

# BattleSetup_Delete has already saved r3-r7 and the original LR. The
# replacement BL returns to DELETE+6 in Thumb state. Preserve the argument,
# replay both displaced instructions and never dereference the dying setup.
# ShinyRuntime.pending and pend_setup are 32-bit words at offsets 680 and 700.
CODE = struct.pack('<14HI',
    0xB406,  # push {r1,r2}
    0x4906,  # ldr r1,[pc,#24]    address of pending
    0x680A,  # ldr r2,[r1]
    0x2A01,  # cmp r2,#1
    0xD104,  # bne resume
    0x694A,  # ldr r2,[r1,#20]    pend_setup
    0x1A12,  # subs r2,r2,r0
    0xD101,  # bne resume
    0x600A,  # str r2,[r1]        equal pointers, r2 is zero
    0x614A,  # str r2,[r1,#20]
    0xBC06,  # resume: pop {r1,r2}
    0x1C06,  # adds r6,r0,#0
    0x2400,  # movs r4,#0
    0x4770,  # bx lr
    0x023CB200 + 680)


def _check(image, installed):
    head = bytearray(image.arm(DELETE, 32))
    owner = bytearray(image.arm(NATIVE, 8192))
    if installed:
        if bl_decode(DELETE+2, head[2:6]) != SLOT or owner[-32:] != CODE:
            raise ValueError('Shiny release hook readback')
        head[2:6] = CODE[22:26]
        owner[-32:] = bytes(32)
    if head[:6] != bytes.fromhex('f8b5 061c 0024') or sha(head) != DELETE_SHA:
        raise ValueError('BattleSetup_Delete preimage')
    # Undo the verified 1.3.5 field-step redirect only in the comparison copy
    # to reuse the native owner identity from the 1.3.4 -> 1.3.5 stage.
    step = 0x023C97C4
    if (bl_decode(step, image.arm(step, 4)) != 0x023D2E54 or
            bl_decode(0x02050C8E, image.arm(0x02050C8E, 4)) != 0x023C9BB8):
        raise ValueError('Shiny step or outcome route')
    owner[step-NATIVE:step-NATIVE+4] = bl_thumb(step, 0x023C9508)
    if any(owner[-32:]) or sha(owner) != NATIVE_SHA:
        raise ValueError('Shiny owner or tail preimage')


def edits(image):
    _check(image, False)
    return [('shiny-release-call', image.offset(DELETE+2, 4), BRANCH),
            ('shiny-release-code', image.offset(SLOT, len(CODE)), CODE)]


def verify(image):
    _check(image, True)
