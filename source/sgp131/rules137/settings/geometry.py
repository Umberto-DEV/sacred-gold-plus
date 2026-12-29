from pathlib import Path
import tempfile,subprocess
from ndspy.narc import NARC
from . import variant as v
from ..menu import rule_menu as m
from . import pace


def check(image):
    body=v.render_header()+v.render(0)
    body=body[:body.index('static unsigned sr_ram')]+'''
static unsigned sr_ram(const void *p,unsigned n,unsigned a){return p && n && a;}
static unsigned sr_overlap(const void *a,unsigned an,const void *b,unsigned bn){return a==b && an && bn;}
'''+body[body.index('static unsigned sr16'):]
    decoder=Path(m.__file__).with_suffix('.c').read_text()
    decoder=decoder[decoder.index('ENTRY u32 rules_text'):decoder.index('typedef struct { u16 max')].replace('ENTRY ','')
    src=v.controller()+'''
typedef unsigned u32;
typedef unsigned short u16;
static unsigned char text[908] __attribute__((aligned(4)));
static unsigned short walking[8*48];
#define PACE_TEXT walking
#define TEXT text
#define RULE_TEXT rules_text
'''+decoder+body+v.local('geometry.c')
    with tempfile.TemporaryDirectory() as w:
        exe=Path(w)/'layout'
        subprocess.run(['clang','-Wall','-Werror','-std=c11','-x','c','-','-o',exe],input=src,text=True,check=True)
        if image is None:return
        payload=b''.join((NARC(image.file(145)).files[0][0x7f50:],image.arm(m.TEXT,m.SCRATCH-m.TEXT),
                          image.arm(pace.BANK,pace.MODE-pace.BANK),NARC(image.file(167)).files[51]))
        result=subprocess.run([exe],input=payload,check=True,stdout=subprocess.PIPE)
        cases,peak=map(int,result.stdout.split())
        return dict(plans=cases,peak=peak)
