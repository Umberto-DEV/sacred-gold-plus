"""F. Native Options surfaces on the authenticated E2 transaction and scene ABI."""
from pathlib import Path
import json
import runpy
import struct
from sgp131.rules137.challenge.settings import variant as e2
from sgp131.rules137.settings.variant import S, UI, patch, includes
from sgp131 import ui_compile as ui, guide_content, release_137

D=Path(__file__).resolve().parent
N=S/'ui-native'

def cut(body,start,end,insert=''):
    left=body.index(start)
    right=body.index(end,left+len(start))
    return body[:left]+insert+'\n'+body[right:]

def catalogue(language, charmap):
    words=runpy.run_path(str(D/'input/testi.py'))
    tables=words['TESTI']
    yes,no={'IT':('Sì','No'),'EN':('Yes','No'),'ES':('Sí','No'),'FR':('Oui','Non'),'DE':('Ja','Nein')}[language]
    rows=list(tables[language])
    rows[22]=[(rows[22][0][0],f"SGP v{release_137.VERSION}"),(yes,no),runpy.run_path(str(D/'input/controller4.py'))['METHOD_HELP'][language]]
    overrides=words['LABELS']
    mapping=['case SGP_UI_ROW_NPC: return 33024u+2*hg_txt[22]+6;']
    strings_extra=list(words['COLORS'][language])
    for key,locales in overrides.items():
        if language in locales:
            mapping.append(f'case SGP_UI_{key}: return 33024u+2*hg_txt[22]+{6+len(strings_extra)};')
            strings_extra.append(locales[language])
    if len(strings_extra)&1:strings_extra.append('')
    rows[22].extend(zip(strings_extra[::2],strings_extra[1::2]))
    codec=ui.module(S/'options/tools/codifica_testo.py','hg_codec')
    if ui.sha(charmap.read_bytes())!=guide_content.CHARMAP_SHA256:
        raise ValueError('charmap')
    glyphs,_=codec.carica_charmap(charmap)
    indices=[0]
    strings=[]
    for row,pages in enumerate(rows):
        if not 1<=len(pages)<=(9 if row==22 else 2): raise ValueError('page count')
        indices.append(indices[-1]+len(pages))
        for pair in pages:
            if len(pair)!=2 or not pair[0]:raise ValueError('lines')
            for line in pair:
                if len(line)>46:raise ValueError('line length')
                strings.append(bytes(glyphs[x]-256 for x in line)+b'\0')
    if len(indices)!=24:raise ValueError('rows')
    data=bytearray(indices)+bytearray(2*len(strings))
    # Share equal strings and suffixes, including empty second lines.
    start=len(data)
    for j in sorted(range(len(strings)),key=lambda i:-len(strings[i])):
        line=strings[j]
        offset=data.find(line,start)
        if offset<0:
            offset=len(data)
            data+=line
        struct.pack_into('<H',data,24+j*2,offset)
    code=('.pushsection .text,"ax",%progbits\n.balign 4\n.local hg_txt\n'
          '.type hg_txt,%object\nhg_txt:\n.byte '+','.join(map(str,data))+
          '\n.size hg_txt,.-hg_txt\n.balign 4\n.popsection\n')
    return '#define HG_OFFSET 256\n__asm__('+json.dumps(code)+');\nextern const unsigned char hg_txt[];\n' + (
       'static inline __attribute__((always_inline)) unsigned hg_label(unsigned id){switch(id){' + ''.join(mapping) + 'default:return id;}}\n')

def bg():
    body=(N/'bg.c').read_text()
    body=patch(body,
        ('static unsigned bg_role(const UiBg *b) {', '''/* The guide also uses bg_create(..., 0) with a static lower LCD.
 * Only the Options installer can arm this marker in an unused descriptor. */
enum { HG_OPTIONS_BANKS = 0x4847 };
static unsigned hg_active(const UiBg *b) {
    return !b->role && b->lowerWindows[1].baseTile==HG_OPTIONS_BANKS;
}
static unsigned bg_role(const UiBg *b) {'''),
        ('for(unsigned i=0;i<12;++i)if(p[i])return 0;', '''unsigned active=hg_active(b);
        for(unsigned i=0;i<12;++i)if(p[i] && (!active || (i!=5 && i!=6 && i!=9 && i!=10)))return 0;
        const UiNativeWindow16 *m=b->lowerWindows;
        if(m->bgId || m->x>31 || m->y>63 || m->width>8 || m->height>3 || m->palette || m->baseTile ||
           m[1].bgId || m[1].x>7 || m[1].y>7 || m[1].width>50 || m[1].height>3 || m[1].palette)return 0;'''),
        ('32)==0x0b1cbb87u);', '32)==(hg_active(b)?0x6790c5d3u:0x0b1cbb87u));'),
        ('B_REG16(0x04001008)==0x1E01', 'B_REG16(0x04001008)==(0x1E01u+(hg_active(b) && b->front==1?256u:0u))'),
        ('planes=b->front<2?2u<<b->front:0;', 'planes=b->front<2?((2u<<b->front)|(hg_active(b)?9u:0u)):0;'),
        ('    B_MAP(b->roots[0],i+1);', '''    /* Move the first footer to SUB once while both LCDs are hidden.
     * Clear both the retained canvas and its corresponding MAIN tiles. */
    if(hg_active(b) && b->front>=2){
        BWord *first=(BWord *)b->roots[3+i]+20*240;
        for(unsigned k=0;k<480;k++){
            B_REG32(0x06200800+4*k)=first[k];
            B_REG32(0x06004b20+i*65536+4*k)=0;
            first[k]=0;
        }
    }
    if(hg_active(b) && b->lowerWindows[1].x){
        BHalf *map=b->roots[1+i];
        for(unsigned j=18;j<22;j++)for(unsigned k=3;k<28;k++)map[32*j+k]=0xd2e9;
    }
    B_MAP(b->roots[0],i+1);'''),
        ('unsigned ui_bg_install_ball(', (D/'fondi.inc').read_text()+'\nunsigned ui_bg_install_ball('),
        ('unsigned lower=b->front<2?', '''if(hg_active(b) && b->front<2){
        unsigned ctl=B_REG16(0x0400000e);
        if(B_REG16(0x04000008)!=0x1d0a || (ctl!=0x1c0b && ctl!=0x120b && ctl!=0x130b && ctl!=0x140b))return 0;
    }
    unsigned lower=b->front<2?'''),
        ('B_A(2u<<i);','B_A((2u<<i)|(hg_active(b)?9u:0u));'),
        ('bg_barrier();b->front=i;b->pending=UI_BG_NONE;ok=1;', '''bg_barrier();b->front=i;
        if(hg_active(b))hg_commit(b,i);
        b->pending=UI_BG_NONE;ok=1;'''),
        ('(void)ui_bg_publish(b,b->callbackGeneration,b->deadline);','''{
        if(b->pending<2)(void)ui_bg_publish(b,b->callbackGeneration,b->deadline);
        else if(hg_active(b) && b->front<2 && b->phase==UI_BG_DISPLAY &&
                bg_layout(b)){
            unsigned v=B_REG16(0x04000006);
            if(v>=192 && v<=b->deadline)hg_slide(b);
        }
    }'''))
    return includes(body,N)

def render(text,language,charmap):
    body=e2.render(text)
    # Share the controller's range on every redraw, including help and confirmation.
    body=cut(body,'static unsigned sr_max(', 'static unsigned sr_state(')
    body=body.replace('sr_max(', 'scalar_max(')
    bank=body[body.index('#ifndef RULE_TEXT'):body.index('static unsigned rule_label(')]
    body=cut(body,'static unsigned sr_footer_match(','static unsigned sr_value_id(')
    body=cut(body,'s->row>PACE_ROW ||','s->search_row>2', '''rule_position(s,s->row)>=rule_count(s) ||
 s->draft.plus.pace>PACE_FAST || s->rules.page ||''')
    body=cut(body,'/* Search has no active selector.', 'unsigned settings_render_build(',
             bank+catalogue(language,charmap)+(D/'render.inc').read_text())
    body=cut(body,'  else if(o->kind==SETTINGS_DRAW_FOOTER)', ' sr_copy(r->out,&plan', '''  else if(o->kind==SETTINGS_DRAW_PREVIEW)hg_words(o->id,out,o->units);
 }''')
    body=cut(body,' if(o->row!=255 && y>=36', ' unsigned first=y>>3')
    body=cut(body,'  if(o->kind==SETTINGS_DRAW_FOOTER &&', ' }return 1;')
    return patch(body,
         ('static unsigned sr_footer_descriptor(', 'static __attribute__((unused)) unsigned sr_footer_descriptor('),
         ('unsigned i,j,n;const unsigned char *text;', 'unsigned i,j,n;'),
         ('o->kind>SETTINGS_DRAW_FOOTER','o->kind>SETTINGS_DRAW_FRAME'))

def painter():
    # Both scenes now use the stock map and no longer paint the old blue rim.
    panel=cut((N/'panel.h').read_text(),'/* Shared blue rim,', '#endif')
    body=patch((UI/'painter.c').read_text(),('#include "../ui-native/panel.h"',includes(panel,N)))
    body=cut(body,'static unsigned sp_background(', 'static unsigned sp_admit(')
    body=cut(body,' if(o->kind==SETTINGS_DRAW_FRAME)return','  if(o->h<16', ''' if(o->kind==SETTINGS_DRAW_FRAME)return
  (p->desired->view==SETTINGS_INFO || p->desired->view==SETTINGS_EXIT_CONFIRM) &&
  p->desired->frame==o->choice+1u && o->choice<20 &&
  o->x==0 && o->y==128 && o->w==240 && o->h==48;
 if(sp_text_kind(o)){
  UiTextSlice s;if(!sp_text(p,o,&s))return 0;''')
    body=cut(body,' if(o->kind==SETTINGS_DRAW_BAND)return', ' return 0;\n}')
    body=cut(body,'static unsigned sp_abs(', 'SettingsPaintStatus settings_paint_step(', (D/'chrome.inc').read_text())
    body=cut(body,'   if(o->kind==SETTINGS_DRAW_FOOTER)', '   r.window=', '''   if(!sp_text(p,o,&r.text))return sp_bad(p,1,7);
   r.fg=hg_ink(o);r.bg=(o->flags&(HG_MESSAGE|HG_CHOICE))?10:0;
   r.shadow=r.bg==10?15:r.fg==10?2:15;''')
    body=cut(body,'  o=&d->ops[p->op_cursor];\n  if(o->kind==SETTINGS_DRAW_FOOTER)', '  p->phase=SP_REPLAY;return SETTINGS_PAINT_MORE;', '  ++p->op_cursor;')
    return includes(patch(body,
        ('if(sp_text_kind(o) || o->kind==SETTINGS_DRAW_FOOTER)', 'if(sp_text_kind(o))'),
        ('} else {sp_geometry(p,o);++p->op_cursor;}', '} else return sp_bad(p,1,7);'),
        ('  } else return sp_bad(p,1,7);\n  return SETTINGS_PAINT_MORE;\n case SP_FONT:\n  fs=fstep_checked(p->font,&p->job,budget);',
         '  } else return sp_bad(p,1,7);\n  /* fall through */\n case SP_FONT:\n  fs=fstep_checked(p->font,&p->job,budget==8?24:budget);'),
        ('frame.y=15;', 'frame.y=18;'),
        ('ok=ui_bg_frame(p->heap,p->bg,p->generation,&frame);','''ok=ui_bg_frame(p->heap,p->bg,p->generation,&frame);
    if(ok && d->view==SETTINGS_EXIT_CONFIRM)
      ((void (*)(UiNativeBgConfig360 *,unsigned char,unsigned char,unsigned char,unsigned char,unsigned char,unsigned char,unsigned short))0x0200E449u)
          (p->bg->roots[0],p->index+1,22,12,8,4,12,0x2e0);''')))

def resource_source():
    # Keep the original CRC-32 including its chaining convention. Only
    # the lookup size changes (one byte instead of two nibbles per step).
    from zlib import crc32
    words=[crc32(bytes([i]),0xffffffff)^0xffffffff for i in range(256)]
    table=('.pushsection .text,"ax",%progbits\n.balign 4\n.local hg_crc\n'
           '.type hg_crc,%object\nhg_crc:\n.word '+','.join(map(str,words))+
           '\n.size hg_crc,.-hg_crc\n.popsection\n')
    body='__asm__('+json.dumps(table)+');\n'+'''
extern const unsigned hg_crc[256];
static unsigned rcrc(unsigned c,const volatile unsigned char *p,unsigned n) {
    while(n--)c=(c>>8)^hg_crc[(c^*p++)&255u];
    return c;
}
'''
    return includes(patch((N/'resource.c').read_text(),
        ('#include "checksum.h"', '#define SGP_UI_CHECKSUM_H\n'+body)),N)


def font_source():
    # The printer saves and restores 642 bytes of native tables per batch.
    # Preserve the byte path for small or unaligned spans and odd tails.
    body=(N/'font.c').read_text()
    body=patch(body,('!budget||budget>8)return UI_FONT_REFUSE;', '!budget||budget>24)return UI_FONT_REFUSE;'))
    body=cut(body," /* Bounded predicted prefix"," if(s!=UI_FONT_ACTIVE)fretire(l,j,s);",''' /* Keep the same admission, native assets, metrics, and job cursor.
  * Only plain glyphs and admitted line breaks can reach this loop.
  * Composite them directly, without changing global printer state or
  * masking interrupts across the blit. Bound the work to one batch. */
 if(!fidentity(l))return fhold(l);
 unsigned pos=j->consumed,x=j->expected_x,y=j->expected_y,lines=j->lines;
 unsigned char colors[4],pairs[16];
 colors[0]=0;colors[1]=j->printer.fg;colors[2]=j->printer.shadow;colors[3]=j->printer.bg;
 for(unsigned i=0;i<16;++i)pairs[i]=colors[i>>2]|(colors[i&3]<<4);
 s=UI_FONT_ACTIVE;
 while(budget && pos<j->units){
  unsigned c=j->text[pos++];
  if(c==0xffff){if(pos!=j->units)goto invalid;s=UI_FONT_DONE;break;}
  if(c==0xe000){
   if(!j->policy||++lines>j->cap||lines>11)goto invalid;
   x=j->printer.x;y+=16;continue;
  }
  if(!c||c>509)goto invalid;
  unsigned w=((const unsigned char *)l->widths)[c-1];
  if(w>16||x+w>j->window.width*8u||y+16>j->window.height*8u)goto invalid;
  hg_glyph((const unsigned short *)l->cache+32*(c-1),(unsigned *)j->window.pixels,
           j->window.width,x,y,w,pairs);
  x+=w;--budget;
 }
 if(s==UI_FONT_ACTIVE && pos==j->units)goto invalid;
 j->printer.current=j->text+pos;j->consumed=pos;j->lines=lines;
 j->printer.current_x=j->expected_x=x;j->printer.current_y=j->expected_y=y;''')
    body=patch(body,("static UiFontStatus fstep_checked(",'''/* Copy one row of the game font to the hidden 4bpp tile bank. The
 * leftmost two pixels share the high nibble of the first halfword.
 * A zero output nibble is transparent just as in CopyGlyphToWindow. */
static void hg_glyph(const unsigned short *src,unsigned *out,unsigned stride,
                     unsigned x,unsigned y,unsigned w,const unsigned char *pairs) {
 for(unsigned col=0;col<w;col+=8,src+=8){
  unsigned dx=x+col,shift=(dx&7u)*4,keep=~0u;
  if(w-col<8)keep>>=(8-w+col)*4;
  for(unsigned r=0;r<16;r++){
   unsigned s=src[r+(r&8)],yy=y+r;
   unsigned v=(pairs[s>>12] | ((unsigned)pairs[(s>>8)&15]<<8) |
             ((unsigned)pairs[(s>>4)&15]<<16) | ((unsigned)pairs[s&15]<<24))&keep;
   if(!v)continue;
   unsigned cover=((v|(v>>1)|(v>>2)|(v>>3))&0x11111111u)*15;
   unsigned *line=out+(yy&~7u)*stride+(yy&7)+(dx&~7u);
   *line=(*line&~(cover<<shift))|(v<<shift);
   if(shift && (cover>>(32-shift))){
    line[8]=(line[8]&~(cover>>(32-shift)))|(v>>(32-shift));
   }
  }
 }
}
static UiFontStatus fstep_checked('''))
    return includes(patch(body,
        (' unsigned char *a=d;const unsigned char *b=s;while(n--)*a++=*b++;', """
 typedef unsigned __attribute__((may_alias)) Word;
 unsigned char *a=d;const unsigned char *b=s;
 if(!(((__UINTPTR_TYPE__)a|(__UINTPTR_TYPE__)b)&3u)){
  while(n>=4){*(Word *)a=*(const Word *)b;a+=4;b+=4;n-=4;}
 }
 while(n--)*a++=*b++;""")),N)


def scene_source(units,text,language='IT',*,charmap):
    source=e2.scene_source(units,text)
    changes=[(e2.controller(),runpy.run_path(str(D/'input/controller4.py'))['controller']())]
    if 'settings-ui/owners.c' in units:
        changes.append((e2.owners(),runpy.run_path(str(D/'color_owner.py'))['owner']()))
    if 'ui-native/resource.c' in units:
        changes.append((f'#include "{N}/resource.c"',resource_source()))
    if 'ui-native/font.c' in units:
        changes.append((f'#include "{N}/font.c"',font_source()))
    if 'ui-native/bg.c' in units:
        changes.append((f'#include "{N}/bg.c"',bg()))
    if 'settings-ui/render.c' in units:
        changes.append((e2.render(text),render(text,language,charmap)))
    if 'settings-ui/painter.c' in units:
        changes.append((f'#include "{UI}/painter.c"',painter()))
    source=patch(source,*changes)
    if 'settings-ui/scene.c' in units:
        source=patch(source,('c->pool,352,epoch','c->pool,416,epoch'))
    if 'ui-native/scene.c' in units:
        source=patch(source,('role==1?352:1024;c->pool_owner','role==1?416:1024;c->pool_owner'),
                            ('role==1?352:1024,0);','role==1?416:1024,0);'))
    source=patch(source,('return set_value(s,row,move_clamped(current_value(s,row),scalar_max(row),delta));',
                         '''unsigned v=current_value(s,row),max=scalar_max(row);
        return set_value(s,row,delta>0?(v==max?0:v+1):(v?v-1:max));'''))
    if 'settings-ui/scene.c' in units:
        source=cut(source,'static void settings_scene_tick(', 'static SettingsResult settings_scene_input(', '''
static unsigned hg_tag(const SettingsState *s){
    unsigned page=hg_page(s->row);
    return s->view==SETTINGS_ROOT ? (page<<3)+1+rule_position(s,s->row)-hg_window(s):
           s->view==SETTINGS_SEARCH ? 1+s->search_row:0;
}''')
        source=patch(source,('static unsigned settings_scene_build(', 'static unsigned hg_tag(const SettingsState *s);\nstatic unsigned settings_scene_build('),
            ('if(a->model.view==SETTINGS_ROOT)a->first=a->desired.first;',
             '''/* Update only the invisible half. The VBlank callback selects
  * its map at the same time as the corresponding Options card. */
 unsigned back=c->bg.front<2?(c->bg.front^1u):0;
 UiResourceSlice tiles,pal;
 unsigned frame=a->model.draft.native.frame;
 if(!bg_begin_allowed(c->heap,&c->bg,c->prefix.generation,back) ||
    !hg_active(&c->bg) || !ui_res_frame(&c->font.resource,frame,0,&tiles) ||
    !ui_res_frame(&c->font.resource,frame,1,&pal))return 0;
 for(unsigned k=0;k<144;k++)B_REG32(0x06201000+back*1024+4*k)=((const BWord *)tiles.data)[k];
 bg_palette(0x050005c0+32*back,pal.data);
 unsigned tag=hg_tag(&a->model);
 if(a->model.view==SETTINGS_SELECTOR)tag=1+a->model.selector_cursor-a->desired.first;
 UiNativeWindow16 *m=c->bg.lowerWindows;
 m->y=tag|(m->y&32);
 m[1].x=a->model.view==SETTINGS_INFO?3u+2u*a->model.draft.native.text:0;
 m[1].height=0;
 if(a->model.view!=SETTINGS_SEARCH && a->model.view!=SETTINGS_SELECTOR &&
    a->model.view!=SETTINGS_ERROR && !(a->model.view==SETTINGS_INFO && a->model.info_origin==SETTINGS_SEARCH)){
    unsigned page=hg_page(a->model.row);
    if(page==2 && !rule_details(&a->model))m[1].height=settings_visible_rows(&a->model)==12?1:2;
 }
 if(a->model.view==SETTINGS_ROOT)a->first=0;'''))
    if 'ui-native/scene.c' in units:
        source=patch(source,('UiSceneResult ui_scene_main(UiSceneContext *x,unsigned *step) {', (D/'feedback.h').read_text()+'\nUiSceneResult ui_scene_main(UiSceneContext *x,unsigned *step) {'),
           ('!ui_bg_install_ball(h,&c->bg,x->generation,ball.data,ball.bytes))','''!ui_bg_install_ball(h,&c->bg,x->generation,ball.data,ball.bytes) ||
     (x->role==1 && !hg_install(&c->bg)))'''),
           ('if(result==SETTINGS_PAINT_UNCHANGED){c->visible_epoch=', """if(result==SETTINGS_PAINT_UNCHANGED){
  /* During a pending paint a same-page cursor move can be coalesced.
     Only submit the latest prepared tag. VBlank owns the cursor registers. */
  UiNativeWindow16 *m=c->bg.lowerWindows;
  if(hg_active(&c->bg) && m->x && (m->y&31) && (m->x>>3)==((m->y&31)>>3))
    m->x=m->y&31;
  c->visible_epoch="""),
           ('  result=settings_scene_input(', '''  unsigned before=hg_tag(&a->model), prior=a->model.view, notice=a->model.notice;
  result=settings_scene_input('''),
           ('  if(result==SETTINGS_CLOSE_DISCARD)', '''  opzioni_hg_feedback(result);
  if(result==SETTINGS_CLOSE_DISCARD)'''),
           ('if(result==SETTINGS_CLOSE_APPLIED){c->close_kind=2;', 'if(result==SETTINGS_CLOSE_APPLIED){opzioni_hg_feedback(result);c->close_kind=2;'),
           ('settings_scene_tick(a,fresh==PHYS_FRESH);', '''unsigned after=hg_tag(&a->model);
  if(changed && !busy && before && after && before!=after && !notice && !a->model.notice &&
    prior==a->model.view && (prior==SETTINGS_ROOT || prior==SETTINGS_SEARCH) &&
    (before>>3)==(after>>3) && c->bg.lowerWindows[0].x==before){
    c->bg.lowerWindows[0].x=after;
    changed=0;
  }else if(changed && !busy){
    unsigned vertical=prior==SETTINGS_ROOT && a->model.view==SETTINGS_ROOT && ((mapped|repeated)&192u);
    c->bg.lowerWindows[0].y=vertical?32:0;
  }'''))
    if 'guide-ui/controller.c' in units:
        if 'ui-native/scene.c' in units:
            source=patch(source,('if(c->phase==SC_PAINT_FIRST && calls>32)calls=32;', '''if(c->phase==SC_PAINT_FIRST && calls>32)calls=32;
 /* Keep the native key sampler running while rendering a Guide article.
  * The pending plan stays immutable until the VBlank handoff. */
 unsigned pulse=SW(SC_SYS+0x30);
 if(c->context->role==2 && c->phase==SC_PAINT && c->sample.held && calls>6) {
    const GuideApp *a=(const GuideApp *)c;
    unsigned limit=a->desired.view==1 && !c->sample.flags &&
       (c->sample.held==64 || c->sample.held==128)?12:6;
    if(calls>limit)calls=limit;
 }'''),
                ('  if(!rio())return SETTINGS_PAINT_HOLD;', '''  if(!rio())return SETTINGS_PAINT_HOLD;
  if(c->context->role==2 && c->phase==SC_PAINT && SW(SC_SYS+0x30)!=pulse)break;'''))
            source=patch(source,
                ('a,fresh,busy||a->model.awaiting_apply,mapped',
                 '''a,fresh,(busy && a->model.view!=SETTINGS_ROOT)||a->model.awaiting_apply,mapped'''))
        module=runpy.run_path(str(D/'guida.py'))
        source=module['innesta'](source,*module['sorgenti_guida'](S))
        # Plain Guide lines are pre-admitted, with no external call between
        # begin and the first bounded blit. Reuse the painter validation.
        source=patch(source,('   p->phase=GP_FONT;\n  }return GUIDE_PAINT_MORE;\n case GP_FONT:',
                            '   p->phase=GP_FONT;\n  } /* fall through */\n case GP_FONT:'),
                     ('fs=fstep_checked(p->font,&p->job,budget);\n  if(fs==UI_FONT_ACTIVE || fs==UI_FONT_DEFER)return GUIDE_PAINT_MORE;',
                      'fs=fstep_checked(p->font,&p->job,budget==8?24:budget);\n  if(fs==UI_FONT_ACTIVE || fs==UI_FONT_DEFER)return GUIDE_PAINT_MORE;'))
        source=runpy.run_path(str(D/'irq.py'))['innesta'](source,crc_compatto=True)
        if 'settings-ui/owners.c' in units:
            source=runpy.run_path(str(D/'palette.py'))['innesta'](
                source,guide='hg_color_decode(HALF(c->prefix.options+2))')
    return source
