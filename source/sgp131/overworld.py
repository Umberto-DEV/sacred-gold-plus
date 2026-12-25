"""Small in-place field changes for the authenticated 1.3.4 -> 1.3.5 build."""
from pathlib import Path
import struct
import tempfile

from sgp12.blz import blz_comprimi_ottimo, blz_decomprimi, ndspy_decomprimi_sicuro
from sgp12.rom import bl_thumb, sha
from . import bag_foreign, ui_compile, ui_resource_verify

INDEX = 0x02007350
READERS = ((2, 0x80), (0xe2, 0x160), (0x292, 0x310))
OPEN_PAIRS = ((0x3f2, 0x406), (0x462, 0x476), (0x4bc, 0x4d0))
STEP = 0x023D2E54
BANNER = 0x021EF874
MAPS = ((12, 0x0210f190, 965, 0x1e58), (32, 0x0210f0f0, 491, 0x0f88),
        (37, 0x0210f0c8, 142, 0x049c), (163, 0x0210ecd8, 18, 0x00bc),
        (14, 0x0210f180, 78, 0x029c), (18, 0x0210f160, 801, 0x1938),
        (17, 0x0210f168, 516, 0x1050), (63, 0x0210eff8, 59, 0x0204))


def require(ok, message):
    if not ok:
        raise ValueError('field: ' + message)


def assemble(directory, name, address, entries):
    """Use the successor toolchain and the repository's internal-relocation loader."""
    source = ui_compile.SOURCE / 'features' / name
    require((source.parent.name in ('shiny', 'overworld') or name == 'capacita-borsa/pockets.S')
            and source.suffix == '.S',
            'assembly source')
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        tmp = Path(tmp)
        compiler, _ = ui_compile._toolchain(tmp, successor=True)
        obj = tmp / 'field.o'
        ui_compile._run([compiler, '-cc1as', '-triple', 'thumbv5te-none-eabi',
                         '-target-cpu', 'arm946e-s', '-filetype', 'obj', '-o', str(obj), str(source)],
                        tmp, {obj.name})
        loader = ui_compile.module(ui_compile.SOURCE / 'features/options/tools/carica_text.py', 'field_loader')
        return loader.load_text(obj.read_bytes(), address, entries)


# Only replace these instructions in the map banner. Keep the native
# upload, string reader, printer, task creation and reversal paths.
BANNER_SPANS = ((0, 0x48), (0x9c, 0x9e), (0xa4, 0xa6), (0xe2, 0xe4),
                (0x11c, 0x11e), (0x124, 0x126), (0x1fa, 0x21c))
SCENE = 'c5ed85217408f3bceea034b1f60bb78c6ec711840a136ddc6fa88339d0682f3b'
SCENE_AFTER = '3fa08d60ec84a482a5a65a39409ccebcb65228e4f13f4d96a459aa4ad75fb97a'
SCENE_BYTES = 109672
INDEX_CODE = '45032fa1ac31dd1ed8086b603d57617664f0fe44bb739a49b9658263ce50b59e'
BANNER_CODE = 'b9f8e0a599019ba5d60a3a1284e61bd36c16a6bf42f4590f8d18cafaba9c8725'
STEP_CODE = '61699b0978b84da417a991b9e55c8b3eccbd0be398a144232a406486c836e737'


def compile_field(directory):
    index, readers = assemble(directory, 'overworld/map_index.S', INDEX,
                              ('into_buffer', 'allocating', 'size_only'))
    banner, names = assemble(directory, 'overworld/map_name.S', BANNER, ('icon_copy',))
    step, hooks = assemble(directory, 'shiny/field_step.S', STEP, ('step', 'batch'))
    require(sha(index) == INDEX_CODE and sha(banner) == BANNER_CODE and sha(step) == STEP_CODE,
            'unexpected assembly output')
    require([readers[k] for k in ('into_buffer', 'allocating', 'size_only')] ==
            [INDEX + start + 1 for start, _ in READERS], 'archive entry points')
    require(names['icon_copy'] == BANNER + 1 and len(banner) == BANNER_SPANS[-1][1], 'banner layout')
    require(0 < len(step) <= 0x023D2F00 - STEP and hooks['step'] == STEP + 1 and
            hooks['batch'] == 0x023D2EA1, 'training tail')
    require(index[0x2cc:0x30c] == b''.join(struct.pack('<IHH', *row[1:]) for row in MAPS),
            'compiled map directory')
    return index, banner, step, hooks


def check_directory(image):
    """Match immutable paths, table sizes and data bases before accelerating any lookup."""
    for archive, pointer, count, gmif in MAPS:
        path = ('a/' + '/'.join(f'{archive:03d}') + '\0').encode('ascii')
        raw = image.file(129 + archive)
        fat = 12 + count * 8
        require(image.arm(0x0210F210 + archive * 4, 4) == struct.pack('<I', pointer) and
                image.arm(pointer, len(path)) == path, 'map path table')
        require(raw[:4] == b'NARC' and raw[12:16] == b'\x10\0\x03\0' and
                raw[16:26] == struct.pack('<4sIH', b'BTAF', fat, count) and
                raw[16+fat:24+fat] == struct.pack('<4sI', b'BTNF', gmif-16-fat) and
                raw[gmif:gmif+4] == b'GMIF', 'map directory')
        for lo, hi in struct.iter_unpack('<II', raw[28:16+fat]):
            require(lo <= hi <= len(raw)-gmif-8, 'map member range')
    # Archive 292 has separate pre- and postimage checks for the two palettes.
    require(sha(image.file(194)) == 'a6e5949f73dd5ff04d85a60078e707d1a2ba015ccc0c1b4549026ddcb9a5c5bb',
            'terrain models')


def limit_terrain_reads(data, base):
    """Use the native asynchronous loader for up to eight reads per model."""
    # Both cases shift r0 by 12. Limit the first and all subsequent reads to
    # 8 KiB, keeping the original buffer, tail, bind and cancellation paths.
    # The largest of the 676 models is 61,420 bytes. Warp loads are separate.
    first, more = 0x021F6654 - base, 0x021F6686 - base
    require(0 <= first and data[first:first+6] == bytes.fromhex('0e20 a568 0003')
            and data[more:more+4] == bytes.fromhex('0e20 0003'), 'terrain read limits')
    data[first] = data[more] = 2


def sign_colors(raw):
    """Keep the original tiles, transparent entry, font and seven other themes."""
    require(sha(raw) == 'dc64e25d2e2b414d1abd058930e0762b9e17fe5d078e67279ef0149c625227c8',
            'area window preimage')
    spans, _, _, base = ui_resource_verify._archive(raw)
    out = bytearray(raw)
    # Native RGB555. Stone signs use blue enamel and a gold rim. Wood keeps
    # the grain and a warmer name plate. Entries 1 and 2 are ink and shadow.
    for member, groups in (
        (1, [(1, (0x2082,0x737a,0x24a3,0x73ff,0x2afd)),
             (8, (0x30e4,0x4d86,0x5e2a,0x6a8c)), (13, (0x7b31,))]),
        (3, [(1, (0x1c86,0x3efd,0x1c88,0x5fdf,0x4f9f,0x435f)),
             (10, (0x1995,0x21d7,0x18cc,0x1132,0x1dd8,0x269c))]),
    ):
        start, end = spans[member]
        require(end-start == 552 and raw[base+start:base+start+4] == b'RLCN', 'area palette')
        for index, colors in groups:
            require(1 <= index and index+len(colors) <= 16, 'area color range')
            struct.pack_into(f'<{len(colors)}H', out, base+start+40+index*2, *colors)
    return bytes(out)


def daylight(raw):
    """Shape midday contrast on outdoor 3D surfaces. Preserve the clock and directions."""
    require(sha(raw) == 'a8475834dc60350910bb3d0d03273fa6038b90e309931b5ff4a3f58c362db799',
            'outdoor light preimage')
    # Native upper time bounds count seconds since midnight divided by two.
    # Directional RGB, diffuse, ambient and emission. No change to specular or light 2.
    colors = {21600: ('24,23,21','16,16,16','9,11,12','13,13,15'),
              27000: ('27,26,22','18,18,17','10,11,13','12,13,15'),
              27900: ('24,23,19','16,16,16','11,12,13','12,12,14')}
    blocks = raw.decode('ascii').split('\r\n\r\n')
    for i, block in enumerate(blocks[:-1]):
        lines = block.split('\r\n')
        end = int(lines[0][:-1])
        if end in colors:
            key, diffuse, ambient, emission = colors.pop(end)
            lines[1] = '1,'+key+','+lines[1].split(',',4)[4]
            lines[5], lines[6], lines[8] = diffuse+',', ambient+',', emission+','
            blocks[i] = '\r\n'.join(lines)
            require(len(blocks[i]) == len(block), 'light record size')
    require(not colors and blocks[-1] == 'EOF', 'outdoor schedule')
    return '\r\n\r\n'.join(blocks).encode('ascii')


def scene_size_word(image):
    """Use only the first 20 bytes of the existing gap. No file moves."""
    start, end = image.files[1]
    new_end = start + SCENE_BYTES
    require(end-start == 109652 and image.records[1][7] == 0x01000000 | (end-start)
            and all(a >= new_end or b <= end for a,b in image.files)
            and image.chunk(end, new_end-end) == b'\xff'*(new_end-end), 'field overlay padding')
    return 0x01000000 | SCENE_BYTES


def compose_scene(image, banner):
    packed, scene = image.file(1), image.overlay(1)
    require(image.records[1][1] == 0x021E5900 and sha(scene) == SCENE and
            sha(packed) == '7e75a92ec2266cadce002c4603b6a860ad9efb3bc0131e6d3eaf0c2087b510da',
            'field overlay preimage')
    data = bytearray(scene)
    start = BANNER - image.records[1][1]
    for lo, hi in BANNER_SPANS:
        data[start+lo:start+hi] = banner[lo:hi]
    # Only the outdoor edge table. Keep the hardware antialiasing and the
    # adjacent table used by interiors and special scenes.
    edges = 0x02208ba0 - image.records[1][1]
    struct.pack_into('<8H', data, edges, 0x1883, *([0x20c4]*7))
    limit_terrain_reads(data, image.records[1][1])
    require(sha(data) == SCENE_AFTER, 'field overlay composition')
    result = blz_comprimi_ottimo(bytes(data), bersaglio=SCENE_BYTES)
    require(len(result) == SCENE_BYTES and blz_decomprimi(result, len(scene)) == data
            and ndspy_decomprimi_sicuro(result, len(scene)) == data, 'field overlay roundtrip')
    return result


MENU = 0x023D4000
DISPATCH = 0x0203BFE4
MENU_BEFORE = '62aaacdc1fac8ae5fabbbdf5e65ffd7c284de422a651cd0c56561ba4645c2dd1'
GRID_AFTER = '05d55537eff23a65e3b0cfc1e51efa540547e6714cc75f34951f16ca3af89cb1'


def fieldbook_code(part):
    require(part['base'] == MENU and 0 < len(part['data']) <= 3072, 'menu capacity')
    code = part['data'].ljust(3072, b'\0')
    require(sha(code) == '9882981810efc0b58c589883f34ffa46816cdb7eb9a4934b706edbdd242170ac',
            'menu code')
    return code, bl_thumb(DISPATCH, part['symbols']['fieldbook_task_input'])


def fieldbook_edits(image, part):
    """Rebind all six grid callbacks and the ARM9 dispatcher in their existing slots."""
    require(sha(image.arm(MENU, 3072)) == MENU_BEFORE and
            image.arm(DISPATCH, 4) == bytes.fromhex('98f3d6fb'), 'menu preimage')
    base = image.records[27][1]
    original = image.file(27)
    grid = bytearray(image.overlay(27))
    require(base == 0x02259F80 and len(original) == 10140 and
            sha(original) == '218645c73bd92f16a9b74fc2f518225b0714d4bfa34aec61229cd4745da634bb' and
            sha(grid) == 'c998ec2bebbb5efa66e49080dbafd5c0fc3124b5ceb7cf90cee50af1524dbf86',
            'grid preimage')
    code, dispatch = fieldbook_code(part)
    symbols = part['symbols']
    for address, name in ((0x0225A0C6,'create'), (0x0225A40E,'touch'), (0x0225A856,'touch'),
                          (0x0225A860,'dpad'), (0x0225A96E,'focus')):
        grid[address-base:address-base+4] = bl_thumb(address, symbols['fieldbook_'+name])
    struct.pack_into('<I', grid, 0x0225A184-base, symbols['fieldbook_frame'])
    require(sha(grid) == GRID_AFTER, 'grid hooks')
    packed = blz_comprimi_ottimo(bytes(grid), bersaglio=len(original))
    require(len(packed) == len(original) and blz_decomprimi(packed, len(grid)) == grid and
            ndspy_decomprimi_sicuro(packed, len(grid)) == grid, 'grid roundtrip')
    return [('field-menu', image.offset(MENU, len(code)), code),
            ('field-dispatch', image.offset(DISPATCH, 4), dispatch),
            ('field-grid', image.files[27][0], packed)]


def verify_fieldbook(image, part):
    code, dispatch = fieldbook_code(part)
    require(image.arm(MENU, len(code)) == code and image.arm(DISPATCH, 4) == dispatch and
            len(image.file(27)) == 10140 and sha(image.overlay(27)) == GRID_AFTER, 'installed menu')


def arm_changes(parts):
    index, _, step, hooks = parts
    return ([(INDEX + lo, index[lo:hi]) for lo, hi in READERS + OPEN_PAIRS]
            + [(STEP, step), (0x023C97C4, bl_thumb(0x023C97C4, hooks['step'])),
               (0x023D1706, bl_thumb(0x023D1706, hooks['batch']))])


def edits(image, parts):
    check_directory(image)
    require(sha(image.arm(0x0200732C, 0x35C)) ==
            '23a77acab1d787e314499fa29c728075c631a7f9b90b134317c03184fbf538af', 'reader layout')
    require(sha(image.arm(0x0200771C, 0x110)) ==
            '085db84db6776888e5bbf972876de3fd5e39346a5a44416ea4868611f06822e2', 'open archive layout')
    # Both hashes cover the displaced calls, the stack frame used by batch,
    # and the full unused tail up to (but excluding) the immutable config.
    require(sha(image.arm(0x023D0100, 11776)) == bag_foreign.POSTIMAGE_SHA256
            and sha(image.arm(0x023C9100, 8192)) ==
            '7f8a30027bc3db2faa10fefc020e1b591f4c8499c1581e33b1086863026ce575'
            and not any(image.arm(STEP, 172)), 'step and storage owners')
    for address, expected in ((0x0205E05E, '6bf3c7fb'), (0x023CB12C, '591a3d02'),
                              (0x023CB1D0, '21133d02451a3d021d1b3d02f0b13c02')):
        require(image.arm(address, len(expected)//2) == bytes.fromhex(expected), 'owner ABI')
    require(not any(image.arm(0x023D3000, 1056)) and not any(image.arm(0x023CB200, 768)),
            'initial state')
    start = image.files[1][0]
    return [('field-scene', start, compose_scene(image, parts[1])),
            ('field-end', image.fat+12, struct.pack('<I', start+SCENE_BYTES)),
            ('field-size', image.y9+32+28, struct.pack('<I', scene_size_word(image))),
            ('field-signs', image.files[292][0], sign_colors(image.file(292))),
            ('field-light', image.files[395][0], daylight(image.file(395)))] + [
        (f'field-{a:08x}', image.offset(a, len(b)), b) for a, b in arm_changes(parts)]


def verify(image, parts):
    check_directory(image)
    require(len(image.file(1)) == SCENE_BYTES and image.records[1][7] == 0x01000000 | SCENE_BYTES
            and sha(image.overlay(1)) == SCENE_AFTER, 'installed field overlay')
    require(sha(image.file(292)) == 'cb2ecfabe4255958cf853a55ee999cb4bde3229c877ff0143895b7cc7dfb38ff'
            and sha(image.file(395)) == '69dae34e7566e30a3eddeaa42ab17ae75ac68226072bc1a4a458f4ceca2eef6a',
            'installed field colors')
    for address, code in arm_changes(parts):
        require(image.arm(address, len(code)) == code, 'installed field code')
