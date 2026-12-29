"""Install the field-only walking pace on an authenticated 1.3.6 base."""
from pathlib import Path
import re
import struct
import tempfile

from sgp12.rom import bl_thumb, sha
from sgp131 import ui_compile, ui_verify


HERE = Path(__file__).resolve().parent
LANGUAGES = ('EN', 'IT', 'FR', 'ES', 'DE')
OWNER, BASE, TEXT, STATE, END = 0x023CE900, 0x023CF100, 0x023CF500, 0x023CF800, 0x023CF900
OWNER_SHA = '25813d2891112f4ac306a01f6694f85c379fcc828fa6539af339053bfdd06e09'
EXPORTS = ('choose', 'gate', 'issue')
SIZE = 872
ENTRIES = dict(choose=0x023CF101, gate=0x023CF321, issue=0x023CF32D)
CODE_SHA = '433489cb05a840ce7e17dbbd18439bcedea8f339c31bb8ce2ec23c3ede2e1fa3'
HOOKS = ((0x02000DF4, 'gate', bytes.fromhex('206b0028')),
         (0x0205D5D6, 'issue', bytes.fromhex('071c301c291c3a1c00f01dfa')))
CALLERS = (
    (0x02000D50, 0x114, '12515efefc5b964c28fdd570d2fffc429f8d5d30d037b97ff68053e6f3eb6163'),
    (0x0205D4B4, 348, '69c2f842f2b9a2954cca67bb24e8e4920d857a2112211a38bd8d3b66d7417f05'),
)
ROUTINES = (
    (0x0206234C, 64, '7695e5ab6aea3b38fae3bae4ca3cb1c72f82a6f1594501cfc332586a686021b5'),
    (0x0205DA1C, 24, '7182265f63ab8a65fc613590db93ea74b0517422b9ce5e207ff0e7a59b309dff'),
    (0x0205C79C, 8, '4132376cc24ed060f169ae680e9933c1fda746dd13477f459a4ab004b19dc501'),
    (0x0206214C, 32, '43cec29be4cd51e27206e0370c4617330169a8dbfc3908a19fd96c477640dd66'),
)
CONTEXT = (
    (0x0200604C, bytes.fromhex('18b581b0041c')),
    (0x0205D44C, bytes.fromhex('101c7047')),
    (0x023D5D64, bytes.fromhex('606a007f042801d1152000e01020400270472076606a007f042800d070bd7047')),
)
POINTER = re.compile(rb'(?=.([\xf1-\xf8])\x3c\x02)', re.DOTALL)


def require(ok, reason):
    if not ok:
        raise ValueError('movement: ' + reason)


def _compile(work, *, report=None):
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        tmp = Path(tmp).resolve()
        compiler, _ = ui_compile._toolchain(tmp, successor=True)
        obj = tmp/'walk.o'
        ui_compile._run([compiler, *ui_compile.FLAGS, '-c', str(HERE/'walk.c'), '-o', str(obj)],
                        tmp, {obj.name, 'walk.su'})
        if report:
            report((tmp/'walk.su').read_text().strip())
        loader = ui_compile.module(ui_compile.SOURCE/'features/options/tools/carica_text.py',
                                   'movement_loader')
        code, symbols = loader.load_text(obj.read_bytes(), BASE, EXPORTS)
        return code, {name: symbols[name] for name in EXPORTS}


def check_code(code, symbols):
    require(type(code) is bytes and 0 < len(code) == SIZE <= TEXT-BASE and
            not SIZE % 2 and sha(code) == CODE_SHA, 'walking code')
    require(symbols == ENTRIES and set(symbols) == set(EXPORTS) and
            len(set(symbols.values())) == len(EXPORTS) and
            all(p & 1 and BASE < p < BASE+SIZE for p in symbols.values()), 'Thumb entries')


def assemble(work):
    parts = _compile(work)
    check_code(*parts)
    return parts


def _check_labels(labels):
    require(type(labels) is bytes and len(labels) == STATE-TEXT, 'label bank')
    for row in struct.iter_unpack('<48H', labels):
        require(0xffff in row, 'label terminator')
        end = row.index(0xffff)
        require(end and all(0 < glyph <= 509 for glyph in row[:end]) and
                not any(row[end+1:]), 'label glyphs or padding')


def _owner(image, parts, labels, installed):
    code, symbols = parts
    check_code(code, symbols)
    _check_labels(labels)
    region = image.arm(OWNER, END-OWNER)
    prefix = region[:BASE-OWNER]
    require(sha(prefix + bytes(END-BASE)) == OWNER_SHA, 'shiny search owner')
    expected = code.ljust(TEXT-BASE,b'\0') + labels + bytes(END-STATE) if installed else bytes(END-BASE)
    require(region[BASE-OWNER:] == expected, 'walking reservation')


def check_owner(before, after, parts, labels):
    """Check all 4 KiB, including the preserved Shiny code and both gaps."""
    _owner(before, parts, labels, False)
    _owner(after, parts, labels, True)
    require(before.arm(OWNER, BASE-OWNER) == after.arm(OWNER, BASE-OWNER), 'search changed')


def _references(image, installed):
    # Direct pointers only, including unaligned literals. Exclude our own
    # already authenticated code. No other module may point into the region.
    seen = set()

    def scan(block, scene=False):
        for match in POINTER.finditer(block):
            pos = match.start()
            word, = struct.unpack_from('<I', block, pos)
            require(installed and scene and not pos % 4 and word in (STATE, TEXT),
                    f'unexpected direct reference {word:#x} at {pos:#x}')
            seen.add(word)

    for address, _, length in image.mapped:
        block = image.arm(address, length)
        if installed and address <= BASE and BASE+SIZE <= address+length:
            offset = BASE-address
            block = block[:offset] + bytes(SIZE) + block[offset+SIZE:]
        scan(block)
    for index in range(len(image.records)):
        scan(image.overlay(index), index == 54)
    if installed:
        require(seen == {STATE, TEXT}, 'Options references')


def hook(site, name, entry):
    if name == 'gate':
        return bl_thumb(site, entry)
    # r0 holds the complete, directed command. Pass it in r2, along with
    # the native player (r6) and object (r5). Save the physical command in
    # r7 for the unchanged follower queue. The next instruction reloads r0.
    require(name == 'issue', 'unknown caller')
    return bytes.fromhex('021c301c291c') + bl_thumb(site+6, entry) + bytes.fromhex('071c')


def _layout(image, language, parts, labels, installed):
    require(language in LANGUAGES, 'language')
    require(image.arm(0x023D7BC0,12) == struct.pack('<3I',0x32435255,2,LANGUAGES.index(language)),
            'Options locale')
    _owner(image, parts, labels, installed)
    for site, value in CONTEXT:
        require(image.arm(site,len(value)) == value, f'context {site:#x}')
    for site, length, pin in ROUTINES:
        require(sha(image.arm(site,length)) == pin, f'native routine {site:#x}')
    require(ui_verify._branch(0x0205D574,image.arm(0x0205D574,4)) == 0x0205D44C and
            ui_verify._branch(0x0205D5DE,HOOKS[1][2][-4:]) == 0x0205DA1C, 'native calls')
    spans = [(OWNER, END-OWNER)]
    for (site, name, old), (start, length, pin) in zip(HOOKS, CALLERS, strict=True):
        expected = hook(site, name, parts[1][name]) if installed else old
        size = len(old)
        require(image.arm(site,size) == expected, f'{name} call')
        if installed:
            pc = site if name == 'gate' else site+6
            require(ui_verify._branch(pc,image.arm(pc,4)) == parts[1][name]-1, f'{name} target')
        block = image.arm(start,length)
        off = site-start
        require(0 <= off <= length-size and sha(block[:off]+old+block[off+size:]) == pin,
                f'{name} caller')
        spans.append((site,size))
    end = 0
    for pos, size in sorted((image.offset(a,n),n) for a,n in spans):
        require(end <= pos and pos+size <= len(image.raw) and
                all(pos+size <= lo or hi <= pos for lo,hi in image.files), 'overlap or bounds')
        end = pos+size
    _references(image, installed)


def edits(image, language, parts, labels):
    """The common composer sorts these edits and owns final overlay 54."""
    _layout(image, language, parts, labels, False)
    code, symbols = parts
    changes = [('movement-'+name, image.offset(site,len(old)), hook(site,name,symbols[name]))
               for site,name,old in HOOKS]
    return changes + [('movement-body', image.offset(BASE,len(code)), code),
                      ('movement-labels', image.offset(TEXT,len(labels)), labels)]


def verify(image, language, parts, labels):
    _layout(image, language, parts, labels, True)
