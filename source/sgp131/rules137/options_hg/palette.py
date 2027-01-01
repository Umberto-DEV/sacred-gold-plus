"""Palette-only transformation of the complete base scene."""
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
OPTIONS_SLOTS = (4, 5, 6)
OPTIONS_ORIGINAL = (0x6A47, 0x6207, 0x59E6)
OPTION_RGB = (
    ('#279DAB', '#248F9F', '#228397'),
    ('#329E62', '#2A9257', '#248350'),
    ('#C76E18', '#B86116', '#A95815'),
    ('#D4533F', '#C34834', '#B03F31'),
)


def rgb555(rgb):
    r, g, b = bytes.fromhex(rgb[1:])
    return (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)


def values():
    """Both scenes use the three original slots in the same palette."""
    return [OPTIONS_ORIGINAL] + [tuple(map(rgb555, row)) for row in OPTION_RGB]


def words():
    return [(a | (b << 16), c) for a,b,c in values()]


def style_code():
    layout = '.pushsection .text,"ax",%progbits\n.balign 4\n.local hg_style_pal\nhg_style_pal:\n'
    for row in words():
        layout += '.word ' + ','.join(map(str, row)) + '\n'
    layout += '.size hg_style_pal,.-hg_style_pal\n.popsection\n'
    return '__asm__(' + json.dumps(layout) + ');\n' + (HERE/'palette.inc').read_text() + '\n'


def _one(scene, old, new):
    if scene.count(old) != 1:
        raise ValueError('Unexpected base anchor: ' + old.splitlines()[0])
    return scene.replace(old, new)


def innesta(scene, *, guide='0u', options='a->model.draft.plus.npc'):
    """Apply after Guide and IRQ source transformations, before compilation."""
    part = 'static unsigned hg_part('
    scene = _one(scene, part, style_code() + part)
    scene = _one(scene, '|| m[1].palette)return 0;', '|| m[1].palette>4)return 0;')
    scene = _one(scene, '!m->width && m[1].baseTile==HG_GUIDE_BANK',
                 '!m->width && m[1].palette<=4 && m[1].baseTile==HG_GUIDE_BANK')

    # Both use the stock title and backgrounds. The font palette is untouched.
    scene = _one(scene, 'B_A((2u<<i)|((hg_active(b)||guide_hg_active(b))?9u:0u));',
                 """unsigned native_planes=(hg_active(b)||guide_hg_active(b))?9u:0u;
        if(native_planes)hg_style_commit(b);
        B_A((2u<<i)|native_planes);""")

    # Options staging follows bg_begin_allowed. ui_bg_ready publishes only
    # after the render job, so the value travels with the corresponding front.
    anchor = ' m[1].x=a->model.view==SETTINGS_INFO?'
    scene = _one(scene, anchor, f' hg_style_request(&c->bg,{options});\n' + anchor)
    anchor = '!guide_hg_install(&c->bg)))return sc_close(c,19);'
    return _one(scene, anchor, anchor + f'\n  if(x->role==2)hg_style_request(&c->bg,{guide});')
