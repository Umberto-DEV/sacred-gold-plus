"""Field streaming, sprite poses and the Surf follower on the authenticated 1.3.5 layout."""
import struct

from sgp12.blz import blz_comprimi_ottimo, blz_decomprimi, ndspy_decomprimi_sicuro
from sgp12.rom import bl_thumb, sha
from sgp13 import consultant
from . import overworld

# Only this successor subdivides the last 512 bytes of the retired field
# guide remainder. Previous installations and their reserve maps are frozen.
START, END = 0x023D5E00, 0x023D6000
PREVIOUS_TAIL = 0x023D5AC0
SURF_SHA = '55e67d871888229155b1d8875ef86d70a8dab1ac389379ade896c8efd3de9fcf'
PASSAGE, PASSAGE_END = PREVIOUS_TAIL, 0x023D5D00
DISPATCH = 0x023D5F76
PASSAGE_SHA = '4e1a68caa36666f9020bb736959b7b3b11705c5e9f15cb9609c34601a51aa703'
CONNECTED_SHA = 'f02a289e81825579e224454cf0b7bf12d5d3e5bb7cf39a4b4dcfd4019602a86e'
BASE, LENGTH = 0x021E5900, 148064
PACKED, GAP = 109672, 408
STREAM_SHA = 'f94361619edaa52a493b53e28d6b2d127034830c1c9885b4ae634a3cdfc3f215'
POSE_CALL, POSE, CATEGORY = 0x021F8E86, 0x021FA250, 0x021FA298
POSE_SHA = '61a327734a9f778795adffba59468cc65a1d848fc8d268373ac8d347f89bcdf4'
POSE_CONTEXT = '4204cc88c385957cafe9ec08dd709503e12f4cb7d7c49bafe42487391d7bc036'
SCENE_SHA = 'a323d6e2f45c68c826059cf6c6a1d800c033a55475386402e07ce02bbdc7b17f'
PACKED_SHA = '466d54c3b23b3e44ccefbfdae2ff49916113c19428a3ec60f60269776e248d80'
POSITION, INITIAL, PREVIEW, QUADRANT = 0x021F5F64, 0x021F5F72, 0x021F5FA0, 0x021F6328
POSITION_BEFORE = '0572d92a2ae349866699f2036a5a5af7eadd05675a83fc4530da024066a13794'
QUADRANT_BEFORE = 'aa1e6b6e48da60cb7b6ec9bdb2f6334e369d9b2320a9436fd24c046b9733638f'
WINDOW_SHA = '2d228c912aaa4bf249cb95e3bfdd6dec737f975e8b6fd39f310bfa962f7ec60b'
TRANSFER, AFTER_BIND, HEADER, AFTER_OFFSETS, BODY = 0x023D5D64, 0x023D5D76, 0x023D5D84, 0x023D5DAC, 0x023D5DC4
TRANSFER_SHA = '9d0a03909dc0ec0035417f47071365901aa1f8ffd5438dde07a3bc6a320077bd'
TASK_SITES = ((0x021F6686, bytes.fromhex('02200003'), TRANSFER),
              (0x021F66D0, bytes.fromhex('207670bd'), AFTER_BIND),
              (0x021FB1B2, bl_thumb(0x021FB1B2, 0x021FB04C), HEADER),
              (0x021FB1CA, bytes.fromhex('01222fe0'), AFTER_OFFSETS),
              (0x021FB1CE, bytes.fromhex('221ce06f'), BODY))


def require(ok, message):
    if not ok:
        raise ValueError('Field transition: ' + message)


def assemble(work):
    code, symbols = overworld.assemble(work, 'overworld/surf.S', START, ('ride', 'draw', 'indoor'))
    require(sha(code) == SURF_SHA and len(code) <= END-START and
            symbols['ride'] == START+1 and symbols['draw'] == START+311 and
            symbols['indoor'] == START+465, 'field code')
    return code, symbols


def check_passage(data):
    """Two 36-step tables follow the Thumb routine and its return address."""
    require(len(data) == 268 + 2 * 36 * 4 <= PASSAGE_END - PASSAGE, 'Surf table size')
    for i, (forward, side, north, south) in enumerate(struct.iter_unpack('<bBbb', data[268:])):
        require(abs(forward) <= 23 and side <= 23 and -8 <= north <= 15 and
                (-8 if i < 36 else -11) <= south <= 0, 'Surf table bounds')
    require(sha(data) == PASSAGE_SHA, 'Surf passage identity')


def assemble_passage(work):
    data, symbols = overworld.assemble(work, 'overworld/passage.S', PASSAGE, ('passage',))
    require(symbols['passage'] == PASSAGE + 1, 'Surf passage entry')
    check_passage(data)
    return data


def connect_passage(code):
    """Redirect only the guarded follower branch. Keep the camera and caller intact."""
    require(sha(code) == SURF_SHA, 'Surf preimage')
    distance = PASSAGE - (DISPATCH + 4)
    require(not distance % 2 and -2048 <= distance < 2048, 'Surf branch range')
    jump = struct.pack('<H', 0xE000 | ((distance // 2) & 0x7FF))
    data = bytearray(code)
    replace(data, START, DISPATCH, b'\x00\x6c', jump)
    require(sha(data) == CONNECTED_SHA, 'Surf branch identity')
    return bytes(data)


def check_transfer(code):
    require(len(code) == START - TRANSFER == 156 and sha(code) == TRANSFER_SHA, 'field transfer code')


def assemble_collision(work):
    names = ('next_chunk', 'after_bind', 'read_header', 'after_offsets', 'read_body')
    code, symbols = overworld.assemble(work, 'overworld/collision.S', TRANSFER, names)
    require([symbols[key] - 1 for key in names] == [target for _, _, target in TASK_SITES],
            'field transfer entries')
    check_transfer(code)
    return code


def check_window(code):
    require(len(code) == 0x3F8 and code[84:0x3C4] == bytes(0x3C4 - 84)
            and sha(code) == WINDOW_SHA, 'window code')


def assemble_window(work):
    names = ('commit_position', 'initial_position', 'preview', 'quadrant')
    code, symbols = overworld.assemble(work, 'overworld/window.S', POSITION, names)
    require([symbols[key] - 1 for key in names] == [POSITION, INITIAL, PREVIEW, QUADRANT],
            'window entries')
    check_window(code)
    return code


def replace(data, base, site, old, new):
    offset = site-base
    require(0 <= offset <= len(data)-len(old) and not offset % 2 and
            len(old) == len(new) and data[offset:offset+len(old)] == old,
            f'unexpected instructions at {site:#x}')
    data[offset:offset+len(old)] = new


def install_window(data, code):
    # The two original bodies have unrelated code between them. Never copy the gap.
    check_window(code)
    for pc, length, digest in ((POSITION, 84, POSITION_BEFORE), (QUADRANT, 52, QUADRANT_BEFORE)):
        old = data[pc-BASE:pc-BASE+length]
        require(sha(old) == digest, 'window preimage')
        replace(data, BASE, pc, old, code[pc-POSITION:pc-POSITION+length])
    for site, old, new in ((0x021F6136, POSITION, INITIAL), (0x021F6172, QUADRANT, PREVIEW)):
        replace(data, BASE, site, bl_thumb(site, old), bl_thumb(site, new))


def install_tasks(data):
    # Redirect asynchronous model and BDHC requests only. Synchronous loads still
    # use the original reader at 0x021FB04C, as do non-north header requests.
    for site, old, target in TASK_SITES:
        replace(data, BASE, site, old, bl_thumb(site, target))


def assemble_pose(work):
    code, symbols = overworld.assemble(work, 'overworld/pose.S', POSE, ('pose_category',))
    require(symbols['pose_category'] == POSE + 1 and len(code) == CATEGORY - POSE
            and code[16:] == bytes(CATEGORY - POSE - 16) and sha(code[:16]) == POSE_SHA,
            'pose branch layout')
    return code[:16]


def check_pose_table(table, category):
    """Prove the two constant answers against the exact table used by training_sprite."""
    require(len(table) == consultant.TABLE_SIZE and sha(table) == consultant.TABLE_SHA,
            'pose table identity')
    rows = list(struct.iter_unpack('<3H', table))
    ids = [row[0] for row in rows]
    require(ids[-1] == 65535 and len(set(ids)) == len(ids) and consultant.SPRITE_ID not in ids,
            'pose table sentinel or duplicate')
    require(ids[304:306] == [519, 520] and all(row[2] >> 10 == 19 for row in rows[304:306])
            and category == b'\x00', 'pose category mismatch')


def install_pose(data, code):
    # Plus redirected 0x021FA248 to training_sprite_category and returns
    # at 0x021FA24E. Only use the start of the retired scan after that POP.
    i = consultant.TABLE_ADDRESS - BASE
    j = 0x02207318 + 19 * 8 + 2 - BASE
    check_pose_table(data[i:i+consultant.TABLE_SIZE], data[j:j+1])
    start = POSE - BASE
    require(sha(data[start-8:CATEGORY-BASE+8]) == POSE_CONTEXT and
            len(code) == 16 and sha(code) == POSE_SHA, 'pose preimage or code')
    replace(data, BASE, POSE_CALL, bl_thumb(POSE_CALL, CATEGORY), bl_thumb(POSE_CALL, POSE))
    data[start:start+16] = code


def stream_scene(raw, symbols, window, pose):
    require(len(raw) == LENGTH and sha(raw) == overworld.SCENE_AFTER, 'overlay preimage')
    data = bytearray(raw)
    for site, old, key in ((0x021F2206, '13f06bfe', 'ride'), (0x021F93FE, '1818a060', 'draw')):
        replace(data, BASE, site, bytes.fromhex(old), bl_thumb(site, symbols[key]))
    # Override the stored preset only at the call used to create the camera.
    site = 0x021E65A6
    replace(data, BASE, site, bl_thumb(site, 0x0203B9A4), bl_thumb(site, symbols['indoor']))
    install_window(data, window)
    install_tasks(data)
    require(sha(data) == STREAM_SHA, 'streaming readback')
    install_pose(data, pose)
    require(sha(data) == SCENE_SHA, 'pose readback')
    return bytes(data)


def pack_scene(data, previous):
    require(len(data) == LENGTH and previous == PACKED, 'overlay geometry')
    packed = blz_comprimi_ottimo(data, bersaglio=109728)
    require(previous <= len(packed) <= previous + GAP and len(packed) % 4 == 0,
            'field overlay capacity')
    require(blz_decomprimi(packed, LENGTH) == ndspy_decomprimi_sicuro(packed, LENGTH) == data,
            'field overlay roundtrip')
    return packed


def edits(image, parts):
    code, symbols, collision, passage, window, pose = parts
    check_transfer(collision)
    check_passage(passage)
    start, end = image.files[1]
    require(image.records[1][:3] == (1, BASE, LENGTH) and
            image.records[1][6:] == (1, 0x01000000 | PACKED) and end-start == PACKED,
            'overlay directory')
    require(image.arm(PREVIOUS_TAIL, END-PREVIOUS_TAIL) == bytes(END-PREVIOUS_TAIL)
            and sha(code) == CONNECTED_SHA, 'retired guide remainder')
    require(image.arm(0x0203B9A4, 6) == bytes.fromhex('6a3000787047'), 'camera getter')
    data = stream_scene(image.overlay(1), symbols, window, pose)
    packed = pack_scene(data, end-start)
    require(len(packed) == 109728 and sha(packed) == PACKED_SHA, 'packed field identity')
    require(image.raw[end:end+GAP] == b'\xff'*GAP and
            all(lo >= end+GAP or hi <= start for i, (lo, hi) in enumerate(image.files) if i != 1),
            'overlay padding')
    changes = [('field-models', start, packed), ('field-helpers', image.offset(START, len(code)), code),
               ('field-transfer', image.offset(TRANSFER, len(collision)), collision),
               ('surf-passage', image.offset(PASSAGE, len(passage)), passage)]
    if len(packed) != PACKED:
        changes.extend([('field-end', image.fat+12, struct.pack('<I', start+len(packed))),
                        ('field-size', image.y9+60, struct.pack('<I', 0x01000000 | len(packed)))])
    return changes
