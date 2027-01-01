"""Fixed overlay and resident ownership for the PC Box hooks."""
from dataclasses import dataclass
import json
import struct

from sgp12.rom import sha
from sgp131 import reserve


def require(ok, message):
    if not ok:
        raise ValueError(message)


LANGUAGES = ('EN', 'IT', 'FR', 'ES', 'DE')
SIZES = dict(zip(LANGUAGES, (152786844, 159029760, 162560728, 162490072, 162932492), strict=True))
OVERLAY, BASE, LENGTH = 14, 0x021E5900, 0x13A80
INITIALIZER = 0x021F9360
RECORD = (OVERLAY, BASE, LENGTH, 0, INITIALIZER, INITIALIZER+4, OVERLAY, 0x0100C980)
FAT = (0x214800, 0x221180)
OVERLAY_SHA = '39981ee7a81c78093e8b6b31b793a7bd9d482b57440ffe94612f798234146e4e'
PACKED_SHA = '85b374d5dba3bc983aa03f99bf2968db8cd637d1314ff6305e2f7a68b8de6306'

WIFI, WIFI_END = 0x023DA000, 0x023DA800
ROOM, ROOM_END, GUARD, GUARD_SIZE = 0x023DA49C, 0x023DA700, 0x023DA6F0, 16
# ARM9 file start, static image, the two preceding autoload sections,
# then the offset within the resident Plus span. BSS occupies no file bytes.
ROOM_OFFSET = 0x4000 + 0x111860 + 8192 + 96 + (ROOM - reserve.BASE)
WIFI_START_SHA = '2b5aa211aeefc14ee67fcbf44e8b67a51a194149667384127374daec8a55a9c6'
WIFI_END_SHA = '5341e6b2646979a70e57653007a1f310169421ec9bdd9f1a5648f75ade005af1'
WIFI_HOOK = (0x020070A8, bytes.fromhex('d3f3e8f9'))
ARENA_HI = (0x020D2BB0, struct.pack('<I', reserve.BASE))


@dataclass(frozen=True)
class Module:
    name: str
    start: int
    size: int
    digest: str
    symbols: tuple
    # (export name, offset from the resident start, old hook address, old native symbol)
    hooks: tuple


NATIVE = {
    'TRAY': 0x021F7185, 'CURSOR': 0x021F708D, 'MENU': 0x021E8545,
    'START_PREV': 0x021F028D, 'START_NEXT': 0x021F0315,
    'UPDATE_PREV': 0x021E92AD, 'UPDATE_NEXT': 0x021E9371,
}
CURSOR = Module(
    'cursor', 0x023DA500, 132, '2011f29f262088a3151050238a8e4c772880328f244f91d39c1e4130516ef4f2',
    ('CURSOR', 'MENU'),
    (('sgp_pc_cursor', 0, 0x021F8744, 'CURSOR'),),
)
SCROLL = Module(
    'scroll', 0x023DA590, 348, 'dfff37a4fb607f524fc280f4c76443af1f973a1931e0335e7f9815efe54955e0',
    ('MENU', 'START_PREV', 'START_NEXT', 'UPDATE_PREV', 'UPDATE_NEXT'),
    (('sgp_pc_start_prev', 0x84, 0x021EB660, 'START_PREV'),
     ('sgp_pc_start_next', 0xF8, 0x021EB67E, 'START_NEXT')),
)
TRAY = Module(
    'tray', ROOM, 96, '577118c81bbf9a85dda6136e6cebb9763721728e242bf34e0ea8d52ff4924ce3',
    ('TRAY',), (('sgp_pc_tray', 0, 0x021F8734, 'TRAY'),),
)
MODULES = (CURSOR, SCROLL, TRAY)
# The early grid entry delegates to CURSOR, inheriting its mode and slot checks.
EARLY = Module(
    'early', ROOM_END, 200, '9f7a5cb84425be386f1cf038737fc1bde55633c02dafe39c37e6584811844619',
    (), (('early_grid', 0, CURSOR.hooks[0][2], 'CURSOR'),),
)
EARLY_END = 0x023DA7E0

# Stage-specific children of the authenticated legacy owner. This layer is
# installed after the older Wi-Fi extractor has checked its empty tail.
BOX_RANGES = (
    ('box.input', ROOM, ROOM_END, GUARD),
    ('box.early', EARLY.start, EARLY_END, EARLY_END-GUARD_SIZE),
)


def overlap(start, end, lower, upper):
    return start < upper and lower < end


def check_registry():
    # The historic catalogue reserves the entire WFC span. Box uses only this
    # literal subdivision after WFC and after Options, never before either.
    policy = json.loads(reserve.MAP.read_text())
    reserve.validate_policy(policy)
    owners = policy['legacy_owners']
    matches = [owner for owner in owners
               if overlap(owner['start'], owner['start']+owner['bytes'], ROOM, EARLY_END)]
    require(len(matches) == 1 and
            (matches[0]['name'], matches[0]['start'], matches[0]['bytes']) ==
            ('sgp.wifi', WIFI, WIFI_END-WIFI), 'Box resident owner differs')
    require(all(WIFI <= lo < limit and limit + GUARD_SIZE == hi <= WIFI_END
                for _, lo, hi, limit in BOX_RANGES), 'Box child or guard exceeds WFC')
    require(reserve.BASE < WIFI < 0x023DA48C == ROOM-GUARD_SIZE and
            ROOM == TRAY.start and TRAY.start+TRAY.size+4 == CURSOR.start and
            CURSOR.start+CURSOR.size <= SCROLL.start and SCROLL.start+SCROLL.size <= GUARD and
            GUARD+GUARD_SIZE == ROOM_END == EARLY.start and
            EARLY.start+EARLY.size+8+GUARD_SIZE == EARLY_END <= WIFI_END-16 < reserve.END and
            ROOM % 4 == ROOM_END % 256 == CURSOR.start % 4 == SCROLL.start % 4 == 0,
            'Box or WFC boundary differs')


def check_image(image, language, *, early_code=b""):
    require(tuple(image.records[OVERLAY]) == RECORD and tuple(image.files[OVERLAY]) == FAT and
            image.records[OVERLAY+1][1] == BASE+LENGTH, 'Box overlay/FAT location differs')
    require(not any(overlap(row[1], row[1]+row[2]+row[3], ROOM, EARLY_END)
                    for row in image.records), 'Box room overlaps an overlay')
    require(image.offset(ROOM, ROOM_END-ROOM) == ROOM_OFFSET and
            all(image.arm(address, len(data)) == data for address, data in (ARENA_HI, WIFI_HOOK)),
            'Box autoload or WFC hook differs')
    tail = image.arm(ROOM_END, WIFI_END-ROOM_END)
    require(sha(image.arm(WIFI, ROOM-WIFI)) == WIFI_START_SHA and
            (not early_code or (len(early_code) == EARLY.size and sha(early_code) == EARLY.digest)) and
            tail.startswith(early_code) and sha(bytes(len(early_code))+tail[len(early_code):]) == WIFI_END_SHA,
            'WFC code, state or retained tail differs')
    require(image.arm(0x023D7BC0, 12) == struct.pack('<3I', 0x32435255, 2, LANGUAGES.index(language)),
            'Options resource language differs')
