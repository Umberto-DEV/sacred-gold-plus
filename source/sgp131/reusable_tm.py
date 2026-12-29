"""Keep a TM after teaching its move through the party menu."""
from sgp12.rom import sha


LEARN = 0x0208254C
SIZE = 0x88
PREIMAGE = '53ddecfd70ef3617b4a9339c0df7c1063238815f2b0dca132b00761f5ab777af'
SITE = 0x020825A6


def edits(image):
    """Require the complete 1.3.6 routine and the adjacent args-offset literal."""
    code = image.arm(LEARN, SIZE)
    if sha(code) != PREIMAGE or image.arm(LEARN + SIZE, 4) != (0x654).to_bytes(4, 'little'):
        raise ValueError('reusable TM: PartyMenu_LearnMoveToSlot preimage')
    # BNE -> B to 0x020825B8. Only the Bag_TakeItem block is bypassed.
    # Keep MoveIsHM, friendship and mood, and the earlier no-item exit.
    return [('reusable-tm', image.offset(SITE, 2), b'\x07\xE0')]
