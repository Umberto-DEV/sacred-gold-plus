"""Bound first stacks and temporary battle lists without changing the save.

The overlay scans 594 slots. Each bit it accepts appends a four-byte copy to
a 0x90-byte row. Bits 2 and 4 both append to row zero, in that order. Limit
only that append mask. Leave inventory, selection, consumption and saving to
their existing owners, even when a row is full.
"""
import struct

from sgp12.blocchi import borsa_lotta as legacy
from sgp12.rom import bl_decode, bl_thumb, sha


HOOK = 0x023DBD98
END = 0x023DBDF0
COUNTS = 0x114F
ROWS = bytes((2, 3, 0, 1, 0))
TABLE = 0x02225CE0
OLD = bytes.fromhex('08b52300fff7b0ff08bd')
ORIGINAL = '859d5fbc13a8014ce44a65edc28badd92049b35e1d3d4003144b4d56ae2974e4'
CANARY = struct.pack('<4I', *(0xCA5A1900 + i for i in range(4)))

# The native scan enforces the limit when merging into a stack, but returns
# the first empty slot without checking the incoming quantity. Both the
# space query and insertion use this same helper, with the cap on the stack.
POCKET = 0x020782DC
ADD_SITES = (0x02078362, 0x02078376)
ADD_SHA = '5538ef4d886a18660c4f8800336263b598a5730a1b3cce00f01d33aae64cd87c'
CAP = 0x023DBF00
CAP_SHA = '88a6736f0cecbc681864ac765c6309ad8480c406f3150fb54b6d1743f3468448'
ADD_GUARD = CAP + 3584  # end of the installed capacity code, below state at 023dd700
ADD_CODE = struct.pack('<18HI',
    0xB430, 0x1E54,     # 00 push {r4,r5} / subs r4,r2,#1 (item)
    0x2586, 0x00AD,     # 04 movs r5,#134 / lsls r5,r5,#2
    0x42AC, 0xD207,     # 08 cmp r4,r5 / bhs refuse
    0x9D02, 0x1E5C,     # 0c ldr r5,[sp,#8] / subs r4,r3,#1 (quantity)
    0x42AC, 0xD203,     # 10 cmp r4,r5 / bhs refuse
    0x4C03, 0x46A4,     # 14 ldr r4,[pc,#12] / mov ip,r4
    0xBC30, 0x4760,     # 18 pop {r4,r5} / bx ip (keep the original LR and stack)
    0xBC30, 0x2000,     # 1c refuse: pop {r4,r5} / movs r0,#0
    0x4770, 0x46C0,     # 20 bx lr / nop
    POCKET | 1)


def _need(ok, what):
    if not ok:
        raise ValueError('Battle Bag: ' + what)


def _guard():
    # Thumb-1 in the existing hook and its padding. Same 8-byte stack frame.
    # At the pinned BL, r0=item, r1=13, r2=heap, r4=app, r5=slot. Reject
    # impossible cells before either getter. Unsigned subtraction excludes 0.
    before = (
        0xB508, 0x1E41,             # 00 push {r3,lr} / subs r1,r0,#1
        0x2386, 0x009B,             # 04 movs r3,#134 / lsls r3,r3,#2 (536)
        0x4299, 0xD21F,             # 08 cmp r1,r3 / bhs reject
        0x8869, 0x3901,             # 0c ldrh r1,[r5,#2] / subs r1,#1
        0x005B, 0x3B49,             # 10 lsls r3,r3,#1 / subs r3,#73 (999)
        0x4299, 0xD219,             # 14 cmp r1,r3 / bhs reject
        0x210D, 0x0023,             # 18 movs r1,#13 / movs r3,r4
    )
    after = (
        0x2800, 0xD012,             # 20 cmp r0,#0 / beq done
        0x490A, 0x1861,             # 24 ldr r1,counts / adds r1,r4,r1
        0x4B0A, 0x780A,             # 28 ldr r3,masks / ldrb r2,[r1]
        # With one place left, bit 2 takes precedence over bit 4. With two
        # places left keep both, exactly as the original constructor does.
        0x2A23, 0xD103,             # 2c cmp r2,#35 / bne row
        0x0742, 0xD501,             # 30 lsls r2,r0,#29 / bpl row
        0x2210, 0x4390,             # 34 movs r2,#16 / bics r0,r2
        0x780A, 0x2A24,             # 38 row: ldrb r2,[r1] / cmp r2,#36
        0xD302, 0x061A,             # 3c blo next / lsls r2,r3,#24
        0x0E12, 0x4390,             # 40 lsrs r2,r2,#24 / bics r0,r2
        0x3101, 0x0A1B,             # 44 next: adds r1,#1 / lsrs r3,r3,#8
        0xD1F6, 0xBD08,             # 48 bne row / done: pop {r3,pc}
        0x2000, 0xBD08,             # 4c reject: movs r0,#0 / pop {r3,pc}
    )
    masks = bytes(sum(1 << bit for bit, dest in enumerate(ROWS) if dest == row)
                  for row in range(4))
    data = (struct.pack('<14H', *before) + bl_thumb(HOOK + 0x1C, legacy.BASE)
            + struct.pack('<24HI', *after, COUNTS) + masks)
    _need(len(data) == END - HOOK, 'guard extent')
    return data


def _check(image, expected):
    resident = image.arm(legacy.BASE, legacy.SIZE)
    entry, limit = HOOK - legacy.BASE, END - legacy.BASE
    _need(sha(resident[:entry] + OLD) == ORIGINAL and resident[limit:] == CANARY,
          'cache or canary changed')
    _need(resident[entry:limit] == expected, 'unexpected hook or padding')
    _need(image.arm(0x02078724, 8) == bytes.fromhex('004b184749ca3d02'),
          'expanded slot getter')

    # Check every instruction governing r4/r5, row stride, order, counts
    # and page clamping against the original pre-hook constructor fingerprint.
    overlay = image.overlay(8)
    base = image.records[8][1]
    _, address, size, digest = next(row for row in legacy.ANCHORS if row[0] == 8)
    start = address - base
    site = legacy.SITE - address
    table = TABLE - base
    _need(0 <= start <= len(overlay) - size and table >= 0
          and overlay[table:table+len(ROWS)] == ROWS, 'category table')
    body = bytearray(overlay[start:start+size])
    _need(bl_decode(legacy.SITE, body[site:site+4]) == HOOK, 'attribute call')
    body[site:site+4] = legacy.PRE
    _need(sha(body) == digest, 'constructor layout')


def _stack_edits(image, installed):
    _need(sha(image.arm(CAP, ADD_GUARD-CAP)) == CAP_SHA and
          image.arm(ADD_GUARD, len(ADD_CODE)) == (ADD_CODE if installed else bytes(len(ADD_CODE))),
          'capacity code or guard location')
    # End immediately before the independent pocket sorting call.
    original = bytearray(image.arm(POCKET, 0x020783D6-POCKET))
    edits = [('bag-new-stack', image.offset(ADD_GUARD,len(ADD_CODE)), ADD_CODE)]
    for site in ADD_SITES:
        at = site-POCKET
        _need(bl_decode(site, original[at:at+4]) == (ADD_GUARD if installed else POCKET),
              'pocket call')
        original[at:at+4] = bl_thumb(site, POCKET)
        edits.append((f'bag-add-{site:08x}', image.offset(site,4), bl_thumb(site, ADD_GUARD)))
    _need(sha(original) == ADD_SHA, 'native scan, limits or callers')
    return edits


def edits(image):
    _check(image, OLD.ljust(END - HOOK, b'\0'))
    return [('bag-battle-rows', image.offset(HOOK, END - HOOK), _guard()),
            *_stack_edits(image, False)]


def verify(image):
    _check(image, _guard())
    _stack_edits(image, True)
