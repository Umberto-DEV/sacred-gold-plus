"""Pure Guide transformation of the Options scene and three Guide translation units."""
from pathlib import Path
import re


GUIDE_UNITS = ("controller", "render", "painter")

# The generated Options scene defines these before bg_role / bg_ready.
BG_ACTIVE = """enum { HG_GUIDE_BANK = 0x4755, HG_GUIDE_FRAMES = 20 };
static unsigned guide_hg_active(const UiBg *b) {
    return !b->role && b->lowerWindows[1].baseTile==HG_GUIDE_BANK;
}
"""

# The same four verified NARC slices as Options. Each view has a stationary
# map in the three slots used by short Options sheets. SUB remains untouched.
BG_GRAPHICS = """
static unsigned guide_hg_install(UiBg *b) {
    if(!hg_stock(b))return 0;
    volatile BHalf *map=(volatile BHalf *)0x0600e000;
    /* Remove the label/value seam from the full-width focus ring. */
    for(unsigned y=0;y<7;++y){
        volatile BHalf *edge=map+1024+32*y;
        edge[15]=edge[16]=edge[14];
    }
    for(unsigned view=0;view<3;++view){
        volatile BHalf *sheet=(volatile BHalf *)(0x06009000+2048*view);
        for(unsigned j=0;j<1024;++j)sheet[j]=j<96?map[j]:8;
        /* Four categories at y=48, five subjects at y=40. Each row has
           the original 24px gutters and a short inset for its arrow. */
        /* The native frame supplies the entire article border. Only the
           flat paper sits behind it, without a second colored outline. */
        if(view==2)for(unsigned j=7;j<21;j++)for(unsigned x=2;x<30;x++)
            sheet[32*j+x]=map[19*32+16];
        for(unsigned y=0,part=0;y<(view==2?3:12+3*view);++y){
            unsigned row=part;
            if(++part==3)part=0;
            volatile BHalf *tile=map+32*(18+row);
            volatile BHalf *line=sheet+32*((view==2?3:6-view)+y);
            for(unsigned x=0;x<32;++x){
                unsigned k=x;
                if(x && x<31){
                    if(view==2 || x<26)k=1;
                    /* Reuse both halves of the stock two-pixel seam, then
                       the two end caps of its inset around the chevron. */
                    else if(x<28)k=x-14;
                    else if(x==28)k=15;
                }
                line[x]=tile[k];
            }
        }
    }
    bg_barrier();
    b->lowerWindows[1].baseTile=HG_GUIDE_BANK;
    return 1;
}
/* Zero denotes the article. The high bit of the four-bit tag identifies
 * the five-row list. The offset moves the same native ring as Options. */
static void guide_hg_cursor(UiBg *b,unsigned index) {
    UiNativeWindow16 *m=b->lowerWindows;
    unsigned tag=index?m->y:m->x;
    unsigned view=tag?tag>>3:2;
    unsigned shift=tag?8*view-8-24*(tag&7):64;
    B_REG16(0x0400000e)=0x120b+256*view;
    /* A message has two tiles to the left and three to the right.
       Center those 31 tiles without cutting the original right edge. */
    B_REG32(0x04000014+4*index)=tag?0:4;
    B_REG32(0x04000010)=shift<<16;
}
"""

SCENE_FOCUS = """/* A cursor update is valid only for a canvas showing these exact list rows. */
static void guide_hg_focus(UiBg *b,unsigned index,const GuideView *cursor) {
    unsigned slot=cursor->depth==2?0:cursor->depth?9+cursor->row-cursor->scroll:1+cursor->category;
    if(slot>13 || (slot>4 && slot<9))return;
    if(index)b->lowerWindows[0].y=slot;
    else b->lowerWindows[0].x=slot;
}
static void guide_hg_follow(GuideApp *a) {
    UiBg *b=&a->common.bg;
    const GuideView *s=&a->model.cursor;
    if(s->depth>=2)return;
    unsigned entry=s->depth?s->category+1:0;
    unsigned scroll=s->depth?s->scroll:0;
    /* VBlank can switch fronts while Main is active. Match the fixed bank's
     * own history and the current submission while the indices are stable. */
    unsigned irq=B_DISABLE();
    unsigned front=b->front;
    if(front<2) {
        const GuideHistory *h=&a->painter.history[front];
        if(h->valid && h->version==b->version[front] && h->plan.view==s->depth &&
           h->plan.entry==entry && h->plan.page==scroll)guide_hg_focus(b,front,s);
        if(a->common.phase!=SC_IDLE && a->desired.view==s->depth &&
           a->desired.entry==entry && a->desired.page==scroll)guide_hg_focus(b,front^1u,s);
    }
    B_RESTORE(irq);
}
"""

# Only the foreground text and small next arrows are composed in RAM.
SCROLL_ROW = """/* A topic occupies exactly three 8px tile rows (24px pitch).
 * Source is the immutable displayed bank, target is the acquired back bank.
 * Never use a pooled heading or a cached slice from a different guide. */
static unsigned gp_scroll_row(GuidePainter *p,const GuideDrawOp *o) {
 const GuidePlan *d=p->desired;
 unsigned front=p->bg->front,k=p->op_cursor;
 if(d->view!=1 || d->count!=7 || k<2 || k>=7 || front>=2 ||
    front==p->index || p->bg->pending!=UI_BG_NONE ||
    !o->text.owner || o->kind!=GUIDE_DRAW_TEXT)return 0;
 const GuideHistory *h=&p->history[front];
 const GuidePlan *v=&h->plan;
 if(!h->valid || h->upper_invalid || h->version!=p->bg->version[front] ||
    v->view!=1 || v->count!=7 || v->entry!=d->entry || v->epoch!=d->epoch ||
    !d->entry || v->page==d->page)return 0;
 unsigned j=d->page>v->page?k+1:k-1;
 if(j<2 || j>=7 || (d->page>v->page?d->page-v->page:v->page-d->page)!=1)return 0;
 /* Require the fixed, non-overlapping layout on both canvases. */
 for(unsigned i=0;i<7;i++){
    unsigned y=i<2?0:36+24*(i-2);
    if(v->ops[i].y!=y || d->ops[i].y!=y || v->ops[i].h!=16 || d->ops[i].h!=16)return 0;
 }
 GuideDrawOp prev;
 sr_copy(&prev,&v->ops[j],sizeof(prev));
 prev.y=o->y;
 unsigned mask=gr_rows(o);
 if(!gr_same(&prev,o) || (p->upper_rows&mask)!=mask)return 0;
 unsigned *to=(unsigned *)gp_window(p,0,p->index)->pixels+240*(o->y>>3);
 const unsigned *from=(const unsigned *)gp_window(p,0,front)->pixels+240*(v->ops[j].y>>3);
 for(unsigned i=0;i<720;++i)to[i]=from[i];
 return 1;
}

"""

PAINT_CHROME = """static void gp_chrome(GuidePainter *p,unsigned screen,unsigned row) {
 UiNativeWindow16 *w=gp_window(p,screen,p->index);
 unsigned *line=(unsigned *)w->pixels+240*row;
 for(unsigned j=0;j<240;++j)line[j]=0;
 const GuidePlan *d=p->desired;
 if(d->view<2)for(unsigned j=0;j<d->count;j++){
    const GuideDrawOp *o=d->ops+j;
    if(o->y && (gr_rows(o)&(1u<<row)))hg_arrow(w,221,o->y+4,1,2,1u<<row);
 }
}
"""


def _replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Unexpected Guide source context: {old.splitlines()[0]}")
    return source.replace(old, new)


def _remove_region(source, start, end, substitute=""):
    left = source.index(start)
    right = source.index(end, left + len(start))
    return _replace(source, source[left:right], substitute)


def _controller(body):
    return _replace(body,
        " return guide_ui_step(s,g,fresh?fresh:repeats&(16|32|64|128|256|512));",
        """ unsigned key=fresh?fresh:repeats&(16|32|64|128|256|512);
 unsigned result=guide_ui_step(s,g,key);
 if(result!=GUIDE_UI_NOOP)
    GUIDE_HG_PLAY_SE(key&2?2368u:key&1?1501u:1500u);
 return result;""")


def _render(body):
    # The outer title and page index never share a line with an entry title.
    # This leaves the entire original 208-pixel measure for each translation.
    body = _remove_region(body, "static unsigned gr_title(", "static unsigned gr_counter(")
    body = _remove_region(body, "/* Four stable upper hint cells.", "static unsigned gr_build(")
    body = _remove_region(body, "UiResourceSlice format,footer;", " b->plan.magic=", """
 UiResourceSlice format;
 if(!gu_view(s,g,&c,&e,&page) || !ui_res_text(r,SGP_UI_FORMAT_POOL,&format) ||
    format.bytes<38 || format.bytes>258)return 0;
 const unsigned short *alpha=format.data;
 for(unsigned i=0;i<14;++i)
    if(!alpha[i] || alpha[i]>509 || !widths[alpha[i]-1] || widths[alpha[i]-1]>16)return 0;
""")
    body = _replace(body, "b->plan.page=s->cursor.page;",
                    "b->plan.page=s->cursor.depth==2?s->cursor.page:s->cursor.depth?s->cursor.scroll:0;")
    body = _remove_region(body, " if(!s->cursor.depth) {if(!gr_uir(", " unsigned pos=", """
 if(!s->cursor.depth) {
    if(c.total!=4 || !gr_uir(b,r,widths,SGP_UI_GUIDE_TITLE,0,5,0,136,10))return 0;
 }else if(!gr_text(b,&c.title,widths,0,s->cursor.depth==2?9:5,0,136,10))return 0;
""")
    body = _replace(body, "screen,232-wide,", "screen,(b->plan.view==2?236:232)-wide,")
    body = _replace(body, "screen?13:3", "2")
    body = _replace(body, "  if(page.lines>7)return 0;",
                    "  if(page.lines>7 || !gr_text(b,&e.title,widths,0,9,20,208,10))return 0;")
    body = _replace(body, "0,16,32+16*i,208,1)", "0,16,48+16*i,208,2)")
    body = _replace(body, "  unsigned selected=s->cursor.depth?s->cursor.row:s->cursor.category;",
                    "  if(s->cursor.depth && (count<5 || start>count-5))return 0;")
    body = _remove_region(body, "   unsigned chosen=start+i==selected;", "\n  }",
        "   if(!gr_text(b,&text,widths,0,1,(s->cursor.depth?36:44)+24*i,208,10))return 0;")
    return _replace(body, " return gr_rail(b,s,g,r,widths,alpha,left,right);", " return 1;")


def _painter(body):
    body = _remove_region(body, "/* Draw each of the eight lines once", "GuidePaintStatus guide_paint_step(", SCROLL_ROW + PAINT_CHROME)
    validated = "  {UiFontRequest r;fzero(&r,sizeof(r));if(!gp_slice(p,o,&r.text))return gp_bad(p,1,8);"
    body = _replace(body, validated, validated + "\n   if(gp_scroll_row(p,o)){++p->op_cursor;return GUIDE_PAINT_MORE;}")
    body = _replace(body,
        """ if(o->screen || o->flags&~7u || !o->color || o->color>13 || o->kind==GUIDE_DRAW_BUTTON)return 0;
 if(o->kind==GUIDE_DRAW_BAND)return o->x==4 && o->w==232 && o->h==20 && !o->text.units;""",
        """ if(o->screen || o->flags ||
    (o->color!=10 && o->color!=2) ||
    (o->kind!=GUIDE_DRAW_TEXT && o->kind!=GUIDE_DRAW_UIR_TEXT))return 0;""")
    body = _replace(body,
        "if(p->bg->front<2 && !p->bg->role) {",
        # A framed map cannot take the unframed front-copy path.
        "if(dirty.full && d->view!=2 && p->bg->front<2 && !p->bg->role) {")
    body = _replace(body, "  if(o->kind==GUIDE_DRAW_BAND)gp_geometry(p,o);\n  if(!o->text.units){++p->op_cursor;return GUIDE_PAINT_MORE;}\n", "")
    body = _replace(body,
        """   r.bg=o->color;r.fg=o->flags&SETTINGS_DRAW_DISABLED?9:(r.bg==2 || r.bg==3)?10:2;
   r.shadow=r.bg;fs=fbegin_checked(p->font,&p->job,&r);""",
        """   r.bg=0;r.fg=o->color;r.shadow=r.fg==10?2:15;
   fs=fbegin_checked(p->font,&p->job,&r);""")
    return _replace(body,
        "  if(p->font->job || (p->full==1 && !ui_bg_unframed(p->heap,p->bg,p->generation)))return gp_bad(p,1,11);\n  gp_contour(p);\n",
        """  if(p->font->job)return gp_bad(p,1,11);
  if(p->full==1) {
   if(d->view==2) {
    UiResourceSlice tiles,palette;
    unsigned index=p->bg->lowerWindows[1].height;
    if(!ui_res_frame(&p->font->resource,index,0,&tiles) ||
       !ui_res_frame(&p->font->resource,index,1,&palette))return gp_bad(p,1,11);
    /* The interior spans all seven 208-pixel lines below the header. */
    UiBgFrame frame={3,7,26,14,tiles.data,tiles.bytes,palette.data,palette.bytes};
    if(!ui_bg_frame(p->heap,p->bg,p->generation,&frame))return gp_bad(p,1,11);
   }else if(!ui_bg_unframed(p->heap,p->bg,p->generation))return gp_bad(p,1,11);
  }
""")


def _background(scene):
    scene = _replace(scene, "static unsigned bg_role(const UiBg *b) {",
                     BG_ACTIVE + "static unsigned bg_role(const UiBg *b) {")
    scene = _replace(scene, "        unsigned active=hg_active(b);",
        """        if(guide_hg_active(b)) {
            const UiNativeWindow16 *m=b->lowerWindows;
            for(unsigned i=0;i<12;++i)if(p[i] && i!=5 && i!=10)return 0;
            return b->lowerRows==UI_BG_STATIC_BALL && !m->height &&
                   (m->x<=4 || (m->x>=9 && m->x<=13)) && (m->y<=4 || (m->y>=9 && m->y<=13)) &&
                   m[1].height<HG_GUIDE_FRAMES &&
                   !m->width && m[1].baseTile==HG_GUIDE_BANK;
        }
        unsigned active=hg_active(b);""")
    for prefix in ("planes=b->front<2?((2u<<b->front)|", "B_A((2u<<i)|"):
        scene = _replace(scene, prefix + "(hg_active(b)?9u:0u)",
                         prefix + "((hg_active(b)||guide_hg_active(b))?9u:0u)")
    scene = _replace(scene, "    if(hg_active(b) && b->front<2){",
                 "    if((hg_active(b)||guide_hg_active(b)) && b->front<2){")
    scene = _replace(scene, "unsigned ui_bg_install_ball(",
                     BG_GRAPHICS + "\nunsigned ui_bg_install_ball(")
    # DrawFrame2Tilemap extends two columns left, three right and one row vertically.
    scene = _replace(scene, "!f->width || f->width>28-f->x || !f->height",
        """!f->width || (f->width>28-f->x && !(guide_hg_active(b) &&
          f->x==3 && f->y==7 && f->width==26 && f->height==14)) || !f->height""")
    scene = _replace(scene, "        if(hg_active(b))hg_commit(b,i);",
        """        if(hg_active(b))hg_commit(b,i);
        else if(guide_hg_active(b))guide_hg_cursor(b,i);""")
    return _replace(scene, "else if(hg_active(b) && b->front<2 && b->phase==UI_BG_DISPLAY &&",
        """else if(b->front<2 && b->phase==UI_BG_DISPLAY && guide_hg_active(b) &&
                bg_layout(b)){
            unsigned v=B_REG16(0x04000006);
            if(v>=192 && v<=b->deadline)guide_hg_cursor(b,b->front);
        } else if(hg_active(b) && b->front<2 && b->phase==UI_BG_DISPLAY &&""")


def _scene(scene):
    scene = _replace(scene,
        "(x->role==1 && !hg_install(&c->bg)))",
        "(x->role==1 ? !hg_install(&c->bg) : !guide_hg_install(&c->bg)))")
    scene = _replace(scene, "!guide_hg_install(&c->bg)))return sc_close(c,19);",
        """!guide_hg_install(&c->bg)))return sc_close(c,19);
  if(x->role==2) {
   unsigned frame=(HALF(c->prefix.options)>>10)&31u;
   c->bg.lowerWindows[1].height=frame<HG_GUIDE_FRAMES?frame:0;
  }""")
    scene = _replace(scene,
        "  if(x->role==2){c->phase=SC_GUIDE_START;return UI_SCENE_MORE;}",
        """  if(x->role==2){
   c->phase=SC_GUIDE_START;
   if(!rio())return UI_SCENE_MORE;
   goto guide_begin_ready;
  }""")
    scene = _replace(scene, " case SC_GUIDE_START: {",
                     " case SC_GUIDE_START: guide_begin_ready: {")
    scene = _replace(scene,
        "  c->phase=SC_LEASES;return UI_SCENE_MORE;\n case SC_LEASES:",
        """  c->phase=SC_LEASES;
  if(!rio())return UI_SCENE_MORE;
  __attribute__((fallthrough));
 case SC_LEASES:""")
    scene = _replace(scene,
        "static unsigned sc_begin(SceneCommon *c,unsigned index) {",
        SCENE_FOCUS + "static unsigned sc_begin(SceneCommon *c,unsigned index) {")
    scene = _replace(scene,
        " return guide_paint_begin(&a->painter,&r)==GUIDE_PAINT_MORE;",
        """ guide_hg_focus(&c->bg,index,&a->model.cursor);
 return guide_paint_begin(&a->painter,&r)==GUIDE_PAINT_MORE;""")
    scene = _replace(scene,
        "  result=sc_guide_input((GuideApp *)c,fresh,busy,mapped,repeated,mode);",
        """  GuideApp *a=(GuideApp *)c;
  result=sc_guide_input(a,fresh,c->bg.front>=2,mapped,repeated,mode);
  if(result==GUIDE_UI_CHANGED)guide_hg_follow(a);""")
    return scene


def innesta(scene_source, controller, render, painter):
    """Return one complete C translation unit. Read and write nothing."""
    scene = _scene(_background(scene_source))
    units = (_controller(controller), _render(render), _painter(painter))
    for name, body in zip(GUIDE_UNITS, units, strict=True):
        pattern = rf'^#include "[^"\n]*/guide-ui/{name}\.c"$'
        matches = re.findall(pattern, scene, flags=re.MULTILINE)
        if len(matches) != 1:
            raise ValueError(f"Expected one Guide unit: {name}")
        if name == "controller":
            body = """#ifndef GUIDE_HG_PLAY_SE
#define GUIDE_HG_PLAY_SE(id) ((void)((int (*)(unsigned short))0x0200604Du)(id))
#endif
""" + body
        scene = _replace(scene, matches[0], body)
    return scene


def sorgenti_guida(features: Path):
    """Read only the three canonical C sources and resolve their header includes."""
    base = features / "guide-ui"
    return tuple(
        re.sub(r'^#include "([^"]+)"',
               lambda match: f'#include "{(base / match[1]).resolve()}"',
               (base / f"{name}.c").read_text(), flags=re.MULTILINE)
        for name in GUIDE_UNITS
    )
