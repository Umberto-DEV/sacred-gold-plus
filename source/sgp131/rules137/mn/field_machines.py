"""Validate and install temporary helpers for field actions."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import struct
import tempfile

HERE=Path(__file__).resolve().parent
START, CFG, MAT, END=0x023C8400,0x023C8FC0,0x023C9080,0x023C9100
CODE_END=0x023C8D20  # Fly bindings and the TM/EV guard follow.
OVERLAY=0x021E5900
TABLE=0x020FE7BC
SCRIPTS=0x020FAD00
MOVES=(15,19,57,70,250,249,127,431)
INDICES=(0,1,2,3,12,4,5,6)
USE=(0x02067F9D,0x0206809D,0x02068151,0x02068201,0x020688A5,0x020682A9,0x02068361,0x02068431)
CHECK=(0x02067F69,0x0206800D,0x020680E1,0x020681C1,0x0206885D,0x02068271,0x02068319,0x020683D1)
NAMES=('cut','fly','surf','strength','whirlpool','smash','waterfall','climb')
COMMANDS={0x8d:('hm_lookup',0x0204D3CD),0xc7:('hm_name',0x020486F1),
          0x190:('hm_strength',0x0204E8CD),0x2d:('hm_message',0x021EF31D)}
ENTRIES=tuple('check_'+key for key in NAMES)+tuple(v[0] for v in COMMANDS.values())+(
    'hm_actor','hm_release','hm_river','hm_descent','hm_banner_ready')
CORE='269860a566478155f068fabf625af822b2f2308b944d8cba6e8b6f1df824519d'
BANK='17e9ec91bf130ca23f3f176c82d4b1253f1d121e183d075cb34245d418d9f62a'
CHARMAP='58861d34f40623fd2a9b29c10a79ee2ec872182285a288381759a3b251412ded'
MANIFEST='e4023ad124853d3f9b7985cf30e32f52bc2007bd8907c1b3abca357eb82e6ed2'
QUESTIONS={'IT':'Vuoi chiamare {0}\nper usare {1}?',
           'EN':'Call {0}\nto use {1}?',
           'FR':'Appeler {0}\npour utiliser {1} ?',
           'DE':'{0} rufen, um\n{1} einzusetzen?',
           'ES':'¿Llamar a {0}\npara usar {1}?'}


def require(ok,detail):
    if not ok:
        raise ValueError('field_machines: '+detail)


def digest(raw):
    return sha256(raw).hexdigest()


def prompt(lang,charmap):
    """One direct MAT, two placeholders filled by the game's own localized banks."""
    from translation.message_codec import Bank
    require(lang in QUESTIONS,'language')
    require(digest(charmap.read_bytes())==CHARMAP,'charmap')
    glyphs={'\n':0xe000}
    for line in charmap.read_text().splitlines():
        if len(line)==6 and line[4]=='=':
            glyphs.setdefault(line[5],int(line[:4],16))
    first,rest=QUESTIONS[lang].split('{0}')
    middle,last=rest.split('{1}')
    words=[]
    for i,chunk in enumerate((first,middle,last)):
        require(all(c in glyphs for c in chunk),'prompt glyph')
        words.extend(glyphs[c] for c in chunk)
        if i<2:
            words.extend((0xfffe,0x100,1,i))
    words.append(0xffff)
    data=Bank.from_words([words]).save()
    require(len(data)<=END-MAT and Bank(data).words==[words],'prompt extent and readback')
    return data


# index, field entry and end, menu entry and end, HM, search sites, names,
# message number, first normal effect after the banner on both routes.
ACTIONS=(
    (0,0x04e,0x18a,0x18a,0x281,0,(0x056,0x0ad),0x0bd,0x18e,1,0x0e0,0x1b5),
    (1,0x281,0x3d9,0x3d9,0x4f6,5,(0x289,),0x2e6,0x3dd,5,0x313,0x40a),
    (2,0x4f6,0x626,0x626,0x738,3,(0x51c,0x576),0x582,0x64b,11,0x60e,0x6d7),
    (3,0x738,0x7d7,0x7d7,0x7ed,7,(0x73e,0x7b5),0x7c1,0x7db,21,0x7cf,0x7e9),
    (4,0x7ed,0x855,0x855,0x880,2,(0x833,),0x83f,0x859,15,0x84d,0x86b),
    (5,0x949,0x9c8,0x9c8,0x9e6,6,(0x94f,0x9a6),0x9b2,0x9cc,25,0x9c0,0x9de),
    (16,0x9e6,0xa65,0xa65,0xa88,4,(0x9ec,0xa43),0xa4f,0xa69,30,0xa5d,0xa7b),
)


def routes(script):
    """Verify operand widths, both entry vectors and all action continuations."""
    require(len(script)==3380,'member 146 size')
    def at(where,fmt,*want):
        require(struct.unpack_from('<'+fmt,script,where)==want,f'script +{where:03x}')
    at(0x4c,'H',0xfd13)
    # No/B never enter an effect, a movement lock or a reward branch.
    stop=0x7e9
    for where in (stop,0x257,0x93d,0x941,0x945):
        at(where,'HH',0x61,2)
    for where,target in ((0x96,0x93d),(0x2cf,0x93d),(0x55c,0x93d),(0x182,0x93d),
                         (0x615,0x93d),(0x6de,0x945),(0x78f,0x941),(0x81e,0x941),
                         (0x98f,0x941),(0xa2c,0x941),(0x3d1,0xceb),(0x4c8,0xceb)):
        at(where,'HiH',0x16,target-where-6,2)
    out=bytearray()
    for index,a,limit_a,b,limit_b,h,find,n1,n2,nm,resume1,resume2 in ACTIONS:
        for i,pc in ((index,a),(index+(7 if index<6 else 1),b)):
            at(4*i,'I',pc-4*i-4)
        for pc in find:
            at(pc,'HHH',0x8d,0x800c,MOVES[h])
        at(n1,'HBHHB',0xc7,0,0x8004 if h==5 else 0x800c,0x2d,nm)
        at(n2,'HBHHB',0xc7,0,0x8000,0x2d,nm)
        start=find[0]
        if h==2:
            start=0x804
            at(start,'HBHHHH',0x2d,14,0x2ea,0x2ec,0x800c,0x2eb)
        for menu,entry,resume,end in ((False,start,resume1,limit_a),
                                      (True,0x648 if h==3 else n2,resume2,limit_b)):
            operand=0x8000 if menu else 0x8004
            if h in (0,5):
                at(resume-4,'HHHHH',0xb7,operand,0x230,int(h==5),0x8005)
            elif h==3:
                at(0x648 if menu else 0x573,'HB',0x190,1)
                at(0x66e if menu else 0x5a5,'HH',0xb7,operand)
                at(resume,'HBHH',0x2d,12,0x32,0x35)
            else:
                at(resume-4,'HH',{7:0xb1,2:0xb2,6:0xb3,4:0xb6}[h],operand)
                if not menu:
                    at(resume,'HiH',0x16,0x941-resume-6,2)
                elif h!=7:
                    at(resume-8,'HH',0x63,0xff)
                    at(resume,'HHHH',0x62,0xff,0x61,2)
            require(entry<resume<end,f'route +{entry:03x}')
            out.extend(struct.pack('<HHHBB',entry,stop,resume,h,nm))
    for pc in (0x16b,0x240,0x3b0,0x4a7):
        at(pc,'HH',0x65,0x800d)
    for pc in (0x3c9,0x4c0):
        at(pc-2,'HHHHH',0x61,0x2f1,0x8007,0x800c,0x8006)
    return bytes(out)


LINKED=None
STACK_USAGE=None


def validate_code(code,entries):
    require(0<len(code)<=CODE_END-START and len(code)%2==0,'code allocation')
    require(set(entries)==set(ENTRIES) and len(set(entries.values()))==len(ENTRIES) and
            all(n&1 and START<n<START+len(code) for n in entries.values()),'entry points')
    require(LINKED==(digest(code),entries),'changed after assembly')


def assemble(work):
    from sgp131 import ui_compile
    global LINKED, STACK_USAGE
    LINKED=STACK_USAGE=None
    core=ui_compile.SOURCE/'features/capacita-borsa/sorgenti'
    for name,pin in (
        ('core.h', '0adf3dd58303da6e6d38de6f052993b64d079f203f7680e8c74882dcb59e261b'),
        ('core.c', '14f7c8d53d74e798760c780e0ba0eb77fee4d75a68da83d9d6b3ed175f07dc70'),
        ('runtime.c', '0ff9b663f9939366d4ea04cb3d9c5b9ec3046a14d2c34ac7b8f37808cf0589ab'),
    ):
        require(digest((core/name).read_bytes())==pin,'Plus Bag '+name)
    with tempfile.TemporaryDirectory(dir=work) as folder:
        tmp=Path(folder).resolve()
        compiler,_=ui_compile._toolchain(tmp, successor=True)
        obj=tmp/'machines.o'
        ui_compile._run([compiler,*ui_compile.FLAGS,'-I',str(core),'-c',str(HERE/'field_machines.c'),'-o',str(obj)],
                        tmp,{obj.name,'machines.su'})
        loader=ui_compile.module(ui_compile.SOURCE/'features/options/tools/carica_text.py','hm_loader')
        code,symbols=loader.load_text(obj.read_bytes(),START,ENTRIES)
        entries={k:symbols[k] for k in ENTRIES}
        require(digest(code)=='2a1deda650d1a9a688d7008949ceffbd705962ec808734d67a4efe96ea9f0976',
                'field actions payload')
        LINKED=(digest(code),entries.copy())
        validate_code(code,entries)
        STACK_USAGE=(tmp/'machines.su').read_text()
        return code,entries


def patch_scene(scene,targets):
    from sgp12.rom import bl_thumb
    require(len(scene)==148064,'overlay 1 geometry')
    out=bytearray(scene)
    for address,old in ((0x021F252E,0x023D8AEC),(0x021F2206,0x023D5E00)):
        off=address-OVERLAY
        require(scene[off:off+4]==bl_thumb(address,old),f'preserve {address:08x}')
    for address,old,name in ((0x021E6BBE,0x023D8040,'hm_descent'),
                             (0x021E7544,0x020542E8,'hm_river')):
        off=address-OVERLAY
        require(scene[off:off+6]==bl_thumb(address,old)+b'\xff\x28',f'gate {address:08x}')
        out[off:off+6]=bl_thumb(address,targets[name])+b'\0\x28'
    return bytes(out)


@lru_cache(maxsize=1)
def pack_scene(scene):
    from sgp12.blz import blz_comprimi_ottimo, blz_decomprimi, ndspy_decomprimi_sicuro
    packed=blz_comprimi_ottimo(scene,bersaglio=109728)
    require(109728<=len(packed)<=110080 and len(packed)%4==0,'field overlay capacity')
    require(blz_decomprimi(packed,len(scene))==scene==ndspy_decomprimi_sicuro(packed,len(scene)),
            'field dual decoder')
    return packed


def overlay_edits(image,entries):
    from sgp131 import field_transition, field_landing
    scene=image.overlay(1)
    first,last=image.files[1]
    require(digest(scene)==field_transition.SCENE_SHA and
            digest(image.file(1))==field_transition.PACKED_SHA and
            digest(image.overlay(2))==field_landing.AFTER,'field preimages')
    require(last-first==109728 and image.records[1][1:3]==(OVERLAY,len(scene))
            and image.records[1][7]==0x1000000+109728,'directory')
    packed=pack_scene(patch_scene(scene,entries))
    out=[('hm-overlay',first,packed)]
    end=first+len(packed)
    if end!=last:
        require(image.chunk(last,end-last)==b'\xff'*(end-last) and
                all(i==1 or lo>=end or hi<=first for i,(lo,hi) in enumerate(image.files)),
                'field gap')
        out.extend([('hm-fat',image.fat+12,struct.pack('<I',end)),
                    ('hm-size',image.y9+60,struct.pack('<I',0x01000000|len(packed)))])
    return out


# Field callbacks in struct Binding order.
NATIVE=(0x021EF31D,0x02067E11,0x021F202D,0x021F2549,0x021F2D69,0x021F28B9,
        0x021F2945,0x02050531,0x02205D69,0x0200604D,0x0201ABED)
BLOCKS=(
    (0x0201abc0,0xc8,'f92e1ab5731e6de38759d38361a5683c84e49645e8a3adc5a200245b712fb00d'),
    (0x02050498,0x138,'58308ed6b5d5fe9143c7e381f9ccdb94470b852a8171ae365c25b91cd4987e77'),
    (0x02067db0,0x1b8,'0c9522817aebe9003d185b0450a11dbce41b1321a33486ee47f3e844447b68ab'))
UNCHANGED={0x35:0x02041169,0x62:0x02041F61,0x63:0x02041F8D,0xb7:0x02043725,
           0xc5:0x020485BD,0xca:0x02048819,0x2ea:0x020476B5,0x2eb:0x0204771D,
           0x2ec:0x02047791}



def bindings(script):
    require(len(NATIVE)==11 and all((p&1) and 0x02000000<p<0x02210000 for p in NATIVE),
            'missing field ABI calibration')
    data=routes(script)+struct.pack('<19I',*CHECK,*NATIVE)
    require(len(data)==188<=MAT-CFG,'binding table')
    return data


def authenticate(image,lang):
    import json
    from ndspy.narc import NARC
    from sgp131 import ui_compile
    manifest=(ui_compile.SOURCE/'distribution/game-1.3.6.json').read_bytes()
    require(digest(manifest)==MANIFEST and lang in QUESTIONS,'base list')
    target=json.loads(manifest)['targets'][lang]
    require(len(image.raw)==target['bytes'] and digest(image.raw)==target['sha256'],'base and language')
    require(digest(image.arm(0x023C8100,4096))==CORE and
            image.arm(START,END-START)==bytes(END-START),'shiny.core owner')
    require(max(row[1]+row[2]+row[3] for row in image.records)==0x0226EC40 and
            image.arm(0x020D2BB0,4)==struct.pack('<I',0x023C8000),'resident bounds')
    require(digest(image.arm(0x023D8040,24))==
            'd63aa86e46fcd985b5042e347b43c18d150b9a786601efcfdf9bd507780b28b7','Waterfall filter')
    require(struct.unpack('<8H',image.arm(0x02100184,16))==MOVES,'discs')
    require(struct.unpack('<8H',image.arm(0x021013C4,16))==
            (15,19,57,70,249,127,431,250),'menu actions')
    for address,size,sha in BLOCKS:
        require(digest(image.arm(address,size))==sha,f'native block {address:08x}')
    for op,expected in UNCHANGED.items():
        require(image.arm(SCRIPTS+4*op,4)==struct.pack('<I',expected),f'native command {op:x}')
    script=NARC(image.file(141)).files[146]
    require(digest(script)==BANK,'member 146')
    return script


def edits(image,lang,built,charmap):
    """Use only the original base. The caller owns shared y9 CRC and final readback."""
    code,entries=built
    validate_code(code,entries)
    script=authenticate(image,lang)
    table=bindings(script)
    text=prompt(lang,charmap)
    def resident(name,address,data):
        return ('hm-'+name,image.offset(address,len(data)),data)
    out=[resident('code',START,code),resident('abi',CFG,table),resident('prompt',MAT,text)]
    for op,(name,old) in COMMANDS.items():
        address=SCRIPTS+4*op
        require(image.arm(address,4)==struct.pack('<I',old),f'command {op:x}')
        out.append(resident(name,address,struct.pack('<I',entries[name])))
    for h,key in enumerate(NAMES):
        address=TABLE+INDICES[h]*8
        require(image.arm(address,8)==struct.pack('<II',USE[h],CHECK[h]),'menu '+key)
        out.append(resident(key,address+4,struct.pack('<I',entries['check_'+key])))
    return out+overlay_edits(image,entries)
