"""Extend the generated base owner without changing either state layout."""

from sgp131.rules137.challenge.settings import variant as e2
from sgp131.rules137.settings.variant import patch


CODEC = '''/* PlayerData +2 is native alignment padding after the two-byte Options.
 * Zero remains the historical/default value. Other owners' bytes stay intact. */
enum { HG_COLOR_COUNT=5, HG_COLOR_TAG=0xc960 };
static unsigned hg_color_decode(unsigned raw) {
    if(!raw)return 0;
    unsigned n=raw-(HG_COLOR_TAG+1u);
    return n<HG_COLOR_COUNT-1u?n+1u:HG_COLOR_COUNT;
}
static inline __attribute__((always_inline)) unsigned hg_color_encode(unsigned value) {
    return value?HG_COLOR_TAG+value:0;
}
'''


def owner(body=None):
    """Return full generated C. An explicitly supplied text must be base owners."""
    if body is None:
        body = e2.owners()
    plus_loop = 'for(r=0;r<5;r++)if(f&(1u<<(r+6))){'
    return patch(body,
        ('static U32 omax(U32 row)', CODEC + 'static U32 omax(U32 row)'),
        ('row==SETTINGS_FRAME?19:1;', 'row==SETTINGS_FRAME?19:row==SETTINGS_NPC?4:1;'),
        ('SettingsSnapshot again;U32 i,j,v,raw;',
         'SettingsSnapshot again;U32 i,j,v,raw,color;'),
        ('oraw(&o);raw=MONO;', 'oraw(&o);raw=MONO;color=HALF(o.options+2);'),
        ('''    for(i=0;i<5;i++){
        v=o.plus_raw[i];''', '''    for(i=0;i<5;i++){
        if(i==3)continue;
        v=o.plus_raw[i];'''),
        ('    if(ocapability()&&!','''    v=hg_color_decode(color);
    if(v<HG_COLOR_COUNT){o.opened.plus.npc=(U8)v;o.opened.editable_rows|=1u<<SETTINGS_NPC;}
    if(ocapability()&&!'''),
        ('if(!oidmemory(&id)||HALF(o.options)!=o.native_raw||BUTTON!=o.button_raw||MONO!=raw||',
         'if(!oidmemory(&id)||HALF(o.options)!=o.native_raw||HALF(o.options+2)!=color||BUTTON!=o.button_raw||MONO!=raw||'),
        (plus_loop+'\n        if(!opavailable(o,r)',
         plus_loop+'''\n        if(r==3){
            if(HALF(o->options+2)!=hg_color_encode(o->opened.plus.npc))return 0;
            continue;
        }
        if(!opavailable(o,r)'''),
        (plus_loop+'\n        v=ovalue(&s->draft,r+6);',
         plus_loop+'''\n        if(r==3){HALF(o->options+2)=(U16)hg_color_encode(s->draft.plus.npc);continue;}
        v=ovalue(&s->draft,r+6);'''),
    )


def innesta(scene):
    """Replace exactly one complete base owner within the generated scene."""
    original = e2.owners()
    return patch(scene, (original, owner(original)))
