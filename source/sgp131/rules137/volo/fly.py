"""Install Fly using the existing Pokégear and field movement."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import struct
import tempfile

HERE = Path(__file__).resolve().parent
START, END = 0x023CA0A4, 0x023CA600
ABI, ABI_END = 0x023C8D20, 0x023C8E10
USE = 0x020FE7C4
ENTRIES = ('fly_draw','fly_use')
NAMES = ('check_fly','hm_actor','hm_release','hm_banner_ready')
LABEL = {'IT':'Vola','EN':'Fly','FR':'Vol','ES':'Vuelo','DE':'Fliegen'}
LINKED = STACK_USAGE = None

# Thumb pointers in native.h order.
# StartMenu return, map, party, departure, recall, spawn, visit, draw, give.
NATIVE = (0x0203CFC1,0x0203EAB1,0x0203E551,0x02067C31,0x02205D69,
          0x0203BB51,0x02066931,0x021FB381,0x021FC3ED)
SITE = 0x021FB362


def require(ok, message):
    if not ok:
        raise ValueError('Fly: '+message)


def digest(raw):
    return sha256(raw).hexdigest()


def bindings(hm):
    require(hm.LINKED is not None,'assemble MN before Fly installation')
    mn=[hm.LINKED[1].get(k) for k in NAMES]
    require(all(a and a&1 and hm.START<a<hm.CODE_END for a in mn)
            and len(set(mn))==4,'MN symbols')
    return struct.pack('<13I',*mn,*NATIVE)


def label(lang, charmap, widths):
    from sgp131 import ui_compile, guide_content
    require(digest(charmap.read_bytes())==guide_content.CHARMAP_SHA256,'charmap')
    require(lang in LABEL and len(widths)==509,'language or font')
    codec=ui_compile.module(ui_compile.SOURCE/'features/options/tools/codifica_testo.py','fly_codec')
    table,_=codec.carica_charmap(charmap)
    words=codec.codifica(LABEL[lang],table)
    require(all(0<w<=509 and widths[w-1] for w in words[:-1]) and
            sum(widths[w-1] for w in words[:-1])<=80,'label width')
    return struct.pack('<HHI%dH'%len(words),len(words),len(words)-1,0xB6F8D2EC,*words)


def points(rows):
    """Retain the warp map, visited bit and selectable rectangle, never the name."""
    require(len(rows)==27*14,'flypoint count')
    result=bytearray()
    for warp,flag,x,y,extent in struct.iter_unpack('<2xHBxBB2xB3x',rows):
        require(warp and flag<38 and x<50 and y<18 and
                0<(extent&15)<=3 and 0<(extent>>4)<=3,'flypoint bounds')
        result.extend(struct.pack('<H4B',warp,flag,x,y,extent))
    return bytes(result)


def check(code, names):
    require(0<len(code)<=END-START and len(code)%2==0,'resident size')
    require(set(names)==set(ENTRIES) and len(set(names.values()))==2 and
            all(a&1 and START<a<START+len(code) for a in names.values()),'entry points')
    require(LINKED==(digest(code),names),'changed after assembly')


def assemble(work):
    from sgp131 import ui_compile
    global LINKED, STACK_USAGE
    LINKED=STACK_USAGE=None
    with tempfile.TemporaryDirectory(dir=work) as folder:
        tmp=Path(folder).resolve()
        compiler,_=ui_compile._toolchain(tmp,successor=True)
        obj=tmp/'fly.o'
        ui_compile._run([compiler,*ui_compile.FLAGS,f'-DFLY_ABI={ABI:#x}',
                         '-c',str(HERE/'fly.c'),'-o',str(obj)],tmp,{obj.name,'fly.su'})
        loader=ui_compile.module(ui_compile.SOURCE/'features/options/tools/carica_text.py','fly_loader')
        code,symbols=loader.load_text(obj.read_bytes(),START,ENTRIES)
        names={k:symbols[k] for k in ENTRIES}
        STACK_USAGE=(tmp/'fly.su').read_text()
        require(digest(code)=='f689a40d02cc961630d647870c0223ae84de2487088b3ca7059426dfa4fea6bb',
                'Fly payload')
        LINKED=(digest(code),names.copy())
        check(code,names)
        return code,names


@lru_cache(maxsize=1)
def pack(data,size):
    from sgp12.blz import blz_comprimi, blz_comprimi_ottimo, blz_decomprimi, ndspy_decomprimi_sicuro
    packed=blz_comprimi(data)
    if len(packed)!=size:
        packed=blz_comprimi_ottimo(data,bersaglio=size)
    require(len(packed)==size and
            blz_decomprimi(packed,len(data))==ndspy_decomprimi_sicuro(packed,len(data))==data,
            'Bag size or dual decode')
    return packed


def bag(image, target):
    from sgp12.rom import bl_thumb
    from sgp131 import release_134
    from sgp131.field_transition import replace
    raw=image.file(15)
    require(len(raw)==22884 and digest(raw)==release_134.SELL_PACKED_POSTIMAGE,'Bag preimage')
    data=bytearray(image.overlay(15))
    base=image.records[15][1]
    require(image.records[15][7]==0x1000000+len(raw),'Bag directory')
    replace(data,base,SITE,bl_thumb(SITE,NATIVE[-2]),bl_thumb(SITE,target))
    return ('fly-bag',image.files[15][0],pack(bytes(data),len(raw)))


def edits(image,lang,built,charmap):
    from ..mn import field_machines as hm
    from ..menu import rule_menu
    from ndspy.narc import NARC
    from sgp131 import victory_road_fly as vr
    code,names=built
    check(code,names)
    hm.authenticate(image,lang)
    require(digest(image.arm(0x02067B00,0x5E0))==
            '05c41e9dd3f1a72af4e57c0bd6e00f3035a4502bb0a72a682823c76754230962','Fly engine')
    require(digest(image.arm(0x0203CF00,0xB80))==
            'edc2bc12d8c7206d56e051659f4a016dc0420fadc9ff2907ae7c3f7a2f2baedf','StartMenu')
    require(image.arm(USE,8)==struct.pack('<II',0x0206809D,0x0206800D),'Fly menu pair')
    require(digest(image.arm(0x023C9100,8192))==rule_menu.SHINY_SHA and
            image.arm(START,END-START)==bytes(END-START),'shiny.native code slot')
    require(hm.CODE_END<=ABI<ABI_END<=0x023C8E20<0x023C8FB0<=hm.CFG and
            image.arm(ABI,ABI_END-ABI)==bytes(ABI_END-ABI),'shiny.core data slot')
    overlay=image.overlay(101)
    require(image.records[101][1]==vr.OVERLAY_RAM and
            overlay[vr.GATE_OFFSET:vr.GATE_OFFSET+24]==vr.GATE_POSTIMAGE,'Fly region gate')
    p=vr.FLYPOINT_TABLE-vr.OVERLAY_RAM
    rows=overlay[p:p+14*27]
    require(rows[-14:]==vr.VICTORY_ROW,'Victory Road warp')
    table=bindings(hm)+points(rows)+bytes(2)
    words=label(lang,charmap,NARC(image.file(145)).files[0][0x7f50:])
    require(len(table)==216 and ABI+len(table)+len(words)<=ABI_END,'ABI size')
    return [('fly-code',image.offset(START,len(code)),code),
            ('fly-table',image.offset(ABI,len(table+words)),table+words),
            ('fly-use',image.offset(USE,4),struct.pack('<I',names['fly_use'])),
            bag(image,names['fly_draw'])]
