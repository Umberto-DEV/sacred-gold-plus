"""Bound the actual Settings planner with the E bank and the installed fonts."""
from pathlib import Path
import subprocess
import tempfile

from ndspy.narc import NARC
from sgp131.rules137.settings import pace
from . import variant as v
from ..menu import rule_menu as menu

# Per speed, 15/17 root rows, 20 EV/IV states, 4 MT, 6 pace.
# Exercise every cursor position even when unreachable using the D-pad.
PLANS = 257 * 3 * (15 + 17 + 2 * (20 + 4 + 6))


def renderer():
    body = v.render_header() + v.render(0)
    body = body[:body.index('static unsigned sr_ram')] + '''
static unsigned sr_ram(const void *p,unsigned n,unsigned a){return p && n && a;}
static unsigned sr_overlap(const void *a,unsigned an,const void *b,unsigned bn){return a==b && an && bn;}
''' + body[body.index('static unsigned sr16'):]
    decoder = Path(menu.__file__).with_suffix('.c').read_text()
    decoder = decoder[decoder.index('ENTRY u32 rules_text'):decoder.index('typedef struct { u16 max')].replace('ENTRY ','')
    if menu.TEXT_CAPACITY != 1152:
        raise ValueError('unexpected text bank size')
    return v.controller() + '''
typedef unsigned u32;
typedef unsigned short u16;
static unsigned char text[1152] __attribute__((aligned(4)));
static unsigned short walking[8*48];
#define PACE_TEXT walking
#define TEXT text
#define RULE_TEXT rules_text
''' + decoder + body


def check_payload(widths=None,text=None,walking=None,catalogue=None):
    driver = v.patch(v.base.local('geometry.c'), ('v<=128', 'v<=256'))
    if driver.count('v==128?') != 2:
        raise ValueError('unexpected invalid-profile cases')
    driver = driver.replace('v==128?', 'v==256?')
    driver = v.patch(driver, ('assert(selected==', 'verify_sheet(&p,&s);assert(selected=='))
    src = renderer() + (v.D/'verify_sheet.c').read_text() + driver
    with tempfile.TemporaryDirectory(dir=v.D) as work:
        exe = Path(work)/'layout'
        subprocess.run(['clang','-Wall','-Werror','-std=c11','-x','c','-','-o',exe],
                       input=src,text=True,check=True)
        if widths is text is walking is catalogue is None:
            return
        if (len(widths),len(text),len(walking)) != (509,1152,768) or not 104<=len(catalogue)<=131072:
            raise ValueError('invalid settings payload sizes')
        result = subprocess.run([exe],input=b''.join((widths,text,walking,catalogue)),
                                check=True,stdout=subprocess.PIPE)
        cases, peak = map(int,result.stdout.split())
        if cases != PLANS or not 0 < peak <= 352:
            raise ValueError('invalid settings layout')
        return dict(plans=cases,peak=peak)


def check(image):
    if image is None:
        return check_payload()
    return check_payload(NARC(image.file(145)).files[0][0x7f50:],
                         image.arm(menu.TEXT,menu.TEXT_CAPACITY),
                         image.arm(pace.BANK,pace.MODE-pace.BANK),
                         NARC(image.file(167)).files[51])
