from pathlib import Path
import re
from sgp131.ui_compile import SOURCE

D=Path(__file__).resolve().parent
PROFILE=D.parent/'rules_profile.h'
S=SOURCE/'features'
UI=S/'settings-ui'


def patch(body,*pairs):
    for line,change in pairs:
        if body.count(line)!=1: raise ValueError(f'Unexpected UI source context {line}')
        body=body.replace(line,change)
    return body


def local(name):
    return (D/name).read_text()


def includes(body,base=UI):
    return re.sub(r'^#include "([^"]+)"',lambda m:f'#include "{(base/m[1]).resolve()}"',body,flags=re.M)


def controller():
    header=patch((UI/'controller.h').read_text(),
        ('SettingsU8 difficulty, wild, animation, npc, wifi;',
         'SettingsU8 difficulty, wild, animation, npc, wifi, pace;'),
        ('SettingsU32 editable_rows;', 'SettingsU32 editable_rows,rule_word,starter_open;'),
        ('SettingsU32 dirty_fields;', 'SettingsU32 dirty_fields; RuleSession rules;'))
    state=patch((UI/'state.c').read_text(),
        ('static void reset_draft(',local('controller.c')+'\nstatic void reset_draft('),
        ('s->draft.shiny.revision = p->revision;', 's->draft.shiny.revision = p->revision; s->rules.value=rule_value(s->snapshot.rule_word);'),
        ('if (fields & 0x7c0u)', '''fields|=rule_fields(s);
    if(s->draft.plus.pace!=s->snapshot.plus.pace)fields|=PACE_FIELD;
    if (fields & 0x707c0u)'''),
        ('static SettingsResult step_root(',local('input.c')+'\nstatic SettingsResult step_root('),
        ('    if (key == SETTINGS_B) {\n        if (!s->dirty_groups)',
         '''    if(s->rules.page || (row>=14 && (key==SETTINGS_Y || key==SETTINGS_A || key==SETTINGS_LEFT || key==SETTINGS_RIGHT)))return rule_input(s,key);
    if (key == SETTINGS_B) {
        if (!s->dirty_groups)'''),
        ('row >= SETTINGS_SHINY_MODE ? SETTINGS_DIFFICULTY :','row >= SETTINGS_SHINY_MODE && row<14 ? SETTINGS_DIFFICULTY :'),
        ('row < SETTINGS_SHINY_MODE ? SETTINGS_SHINY_MODE : row;', '(row < SETTINGS_SHINY_MODE || row>=14) ? SETTINGS_SHINY_MODE : row;'),
        ('row = move_clamped(row, settings_visible_rows(s) - 1, key == SETTINGS_UP ? -1 : 1);',
         'row=rule_row(move_clamped(rule_position(row),settings_visible_rows(s)+2,key==SETTINGS_UP?-1:1));'),
        ('before = s->row;\n    if (s->row >= settings_visible_rows(s)) s->row', 'before = s->row; if (s->row>PACE_ROW || (s->row<14 && s->row >= settings_visible_rows(s))) s->row'))
    return (f'#include "{PROFILE}"'+'\ntypedef struct { unsigned char value,temp,cursor,page; } RuleSession;\n'
            +includes(header)+'\n'+includes(state))


def owner_test(body=None):
    if body is None: body=(UI/'owners.c').read_text()
    def part(start,end):
        return body[body.index('static '+start):body.index('static '+end)]
    return ('#include "owners.h"\n#define U32 SettingsU32\n#define U8 SettingsU8\n#define U16 SettingsU16\n'+
            part('int oequal(','int orange(')+part('U32 omax(','int opavailable(')+
            part('int omodel(','int oaudioready('))


def owners():
    guard='''#define RULE_EV(save) ((unsigned (*)(unsigned,unsigned))0x023C8E21u)(save,0)
#define PACE WORD(0x023CF800u)
static unsigned rule_word(unsigned save){
    return WORD(save+0x2305c)==0xde4 && WORD(0x021D2228u)==save ? WORD(save+0x10ac) : ~0u;
}
static unsigned rule_starter(unsigned save){
    return !HALF(save+0xe54) && !(BYTE(save+0x10e1)&4);
}
'''+local('gate.c')+local('field.c')
    return includes(patch((UI/'owners.c').read_text(),
        ('sizeof(SettingsOwners)==252','sizeof(SettingsOwners)==260'),
        ('sizeof(OwnerTransaction)==492','sizeof(OwnerTransaction)==512'),
        ('ENTRY U32 settings_owner_capture(',guard+'\nENTRY U32 settings_owner_capture('),
        ('ocopy(out,&o,sizeof(o));ocopy(snapshot,',
         '''unsigned pace=PACE;
    o.opened.plus.pace=pace<=PACE_FAST?pace:0;
    o.opened.rule_word=rule_word(o.save); o.opened.starter_open=rule_starter(o.save);
    ocopy(out,&o,sizeof(o));ocopy(snapshot,'''),
        ('if(f&0x7c0u)g|=SETTINGS_PLUS;',
         '''if(s->rules.value>127)return 0; unsigned delta=s->rules.value^rule_value(o->opened.rule_word);
    if(delta&95u)f|=65536;
    if(delta&32u)f|=131072;
    if(s->draft.plus.pace>PACE_FAST)return 0;
    if(s->draft.plus.pace!=o->opened.plus.pace)f|=PACE_FIELD;
    if(f&0x707c0u)g|=SETTINGS_PLUS;'''),
        ('return s->awaiting_apply==1&&','return !s->rules.page && s->awaiting_apply==1&&'),
        ('if(!oidmemory(&id)||!omodel(o,s,&f)||!oaudioready(o,s))return 0;',
         '''if(!oidmemory(&id)||!omodel(o,s,&f)||!oaudioready(o,s))return 0;
    if((f&0x60000u) && !rule_options(id.fs))return 0;
    if((f&PACE_FIELD) && PACE!=o->opened.plus.pace)return 0;
    if((f&0x30000u) && rule_gate(s,rule_word(id.save),rule_starter(id.save),id.save))return 0;'''),
        ('if(!odirty(owners,state))return oreject(state,owners,&id,result);',
         '''state->rules.cursor=0;
    if(!odirty(owners,state)){
        unsigned reason=rule_gate(state,rule_word(id.save),rule_starter(id.save),id.save);
        if(reason && reason<=4)state->rules.cursor=39+reason;
        return oreject(state,owners,&id,result);
    }'''),
        ('if(f&(1u<<SETTINGS_BUTTON))BUTTON=', '''if(f&PACE_FIELD)PACE=s->draft.plus.pace;
    if(f&0x30000u)WORD(o->save+0x10ac)=rules_encode(s->rules.value);
    if(f&(1u<<SETTINGS_BUTTON))BUTTON=''')))


def render_header():
    return includes(patch((UI/'render.h').read_text(),
        ('unsigned a,b; unsigned short id,offset,units,flags;', 'unsigned short a,b,id,offset,units,flags;'))) + '''
_Static_assert(sizeof(SettingsDrawOp)==20 && sizeof(SettingsRenderPlan)==992, "plan");
_Static_assert(SETTINGS_RENDER_OPS==48 && SGP_UI_FOOTER_LAYOUT_COUNT<=65535, "draw capacity");
_Static_assert(sizeof(((SgpShinySnapshot*)0)->denominator)==2, "denominator");
'''


def render(text):
    external=f'#ifndef RULE_TEXT\n#define RULE_TEXT ((unsigned (*)(unsigned,unsigned short *,unsigned)){text|1:#x}u)\n#endif\n'
    return includes(patch((UI/'render.c').read_text(),
        ('''  /* exact /10 for these ten powers, bounded 32-step bit quotient */
  {unsigned q=0,r=0,i;for(i=32;i;i--){r=(r<<1)|((power>>(i-1))&1);q<<=1;if(r>=10){r-=10;q++;}}power=q;}''','''  /* power is divisible by 10, and 5u * 0xcccccccdu == 1u. */
  power=(power>>1)*0xcccccccdu;'''),
        ('unsigned short text[22];unsigned n=sr_digits','if((a|b)>65535u)return 0; unsigned short text[22];unsigned n=sr_digits'),
        ('s->row>=settings_visible_rows(s) ||', '''s->row>PACE_ROW || s->draft.plus.pace>PACE_FAST || (s->row<14 && s->row>=settings_visible_rows(s)) ||
 s->rules.value>127 || s->rules.page>3 || (s->rules.page && (s->view!=SETTINGS_ROOT || s->row<14 ||
 s->rules.temp>127 || s->rules.cursor>PACE_CURSOR || (s->rules.cursor==5)!=(s->row==15) ||
 (s->rules.cursor==PACE_CURSOR)!=(s->row==PACE_ROW) ||
 (s->row==PACE_ROW && (s->rules.temp>PACE_FAST || s->rules.page>2)))) ||'''),
        ('static unsigned sr_root(',external+local('panel.c')+'\nstatic unsigned sr_root('),
        ('total=settings_visible_rows(s)+3,sel=s->row+1+(s->row>=6)+(s->row>=11)', 'total=settings_visible_rows(s)+6,sel=rule_position(s->row)+1+(s->row>=6)+(s->row>=11 && s->row<14)'),
        ('j==7 || j==13','j==7 || j==16'),
        ('row=j-1-(j>7)-(j>13);if(!sr_row', '''row=rule_row(j-1-(j>7)-(j>16));
   if(row>=14){if(!rule_pair(p,r,row==14?0:row-10,36+i*20,row==s->row,0))return 0;}
   else if(!sr_row'''),
        ('unsigned n,w,l,id=0;', '''unsigned n,w,l,id=r->state->rules.cursor;
 if(id>=40 && id<=43)return rule_label(p,r,id,38,0,0);
 id=0;'''),
        ('p->view=s->view;', 'p->view=s->view; if(s->rules.page)return rule_sheet(p,r);'),
        ('settings_visible_rows(s):settings_selector_count(s);n=s->view==0?s->row+1:', 'settings_visible_rows(s)+3:settings_selector_count(s);n=s->view==0?rule_position(s->row)+1:'),
        ('else if(o->kind==SETTINGS_DRAW_PREVIEW){text=', '''else if(o->kind==SETTINGS_DRAW_PREVIEW && o->id>=32768)rule_text(o->id-32768,out,o->units);
  else if(o->kind==SETTINGS_DRAW_PREVIEW){text=''')))


def scene_source(units,text):
    native=S/'ui-native'
    painter=includes(patch((UI/'painter.h').read_text(),
        ('History)==1196','History)==1004'),('Painter)==3320','Painter)==2936')))
    sources=[controller(), render_header(), painter, includes(patch((native/'scene.h').read_text(),
        ('sizeof(SettingsApp)==6208','sizeof(SettingsApp)==5652')),native)]
    for name in units:
        path=S/name
        if name=='settings-ui/state.c':continue
        if name=='settings-ui/render.c':body=render(text)
        elif name=='settings-ui/owners.c':body=owners()
        elif name=='settings-ui/scene.c':
            body=includes(patch(path.read_text(),('c->pool,256,epoch','c->pool,352,epoch')))
        elif name=='ui-native/scene.c':
            body=includes(patch(path.read_text(),
                ('case SC_UIR_WAIT:', '''case SC_UIR_WAIT: {
  unsigned requested_role=x->role;'''),
                ('c->phase=x->role==2?SC_GUIDE_START:SC_LEASES;return UI_SCENE_MORE;', '''if(x->app!=(unsigned)c || x->role!=requested_role ||
     c->phase!=SC_UIR_WAIT)return UI_SCENE_HOLD;
  if(x->role==2){c->phase=SC_GUIDE_START;return UI_SCENE_MORE;}
  /* The final resource poll completed synchronously. Keep the same
   * checks on both routes, including a retry after interrupts resume. */
  c->phase=SC_LEASES;
  if(!rio())return UI_SCENE_MORE;
  goto acquire_ready_settings;
 }'''),
                ('case SC_LEASES:', '''case SC_LEASES:
 acquire_ready_settings:
  if(x->role==1) {
   if(!sc_context(x,step) || x->flags || x->physical_token || *step!=1 ||
      x->app!=(unsigned)c || x->heap_token!=(unsigned)h || !sc_app(x) ||
      c->phase!=SC_LEASES || c->acquired!=(SC_OWNER|SC_UIR))return UI_SCENE_HOLD;
   if(c->resource.failed || c->resource.cancelled)return sc_close(c,6);
   if(c->resource.phase!=UI_RES_READY || c->resource.heap!=h || !c->resource.root ||
      c->resource.published || !ui_res_can_release(&c->resource))return UI_SCENE_HOLD;
  }'''),
                ('c->context->role==1?256:1024','c->context->role==1?352:1024'),
                ('x->role==1?256:1024','x->role==1?352:1024')),native)
        else:body=f'#include "{path}"'
        sources.append(body)
    return '\n'.join(sources)+'\n'


def compile_scene(work,text):
    import tempfile
    from sgp131 import ui_compile as u, update
    from sgp131.ui_compile import require,sha
    baseline=u.compile_payloads(update.CONFIG,work,successor=True,compact_heap=True)
    require(sha(baseline['dynamic54']['data'])==update.PAYLOAD,'reproduce dynamic 54')
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        tmp=Path(tmp).resolve()
        compiler,_=u._toolchain(tmp,successor=True)
        src=tmp/'scene.c'
        src.write_text(scene_source(u.SCENE_UNITS,text))
        profile=PROFILE
        pin=sha(profile.read_bytes())
        args=[compiler,*u.FLAGS,*['-D'+k+'='+str(v) for k,v in sorted(baseline['scene']['defines'].items())],
              '-MMD','-MF','-','-MT','scene.o','-E','-P',str(src),'-o',str(tmp/'local.c')]
        deps=u._run(args,tmp,{'scene.c','local.c'}).replace('\\\n','').split()
        require(deps[:2]==['scene.o:',str(src)] and str(profile) in deps,'scene dependencies')
        for dep in deps[2:]:
            p=Path(dep).resolve()
            expected=pin if p==profile else u.SOURCE_PINS[str(p.relative_to(u.SOURCE))]
            require(expected==sha(p.read_bytes()),'changed dependency')
        from .limited import internalize
        opt=tmp/'local.c'
        from .footer import compact
        packed = compact(internalize(opt.read_text()))
        opt.write_text(packed)
        u._run([compiler,*u.FLAGS,'-fno-inline-functions','-c',str(opt),'-o',str(tmp/'scene.o')],tmp,
               {'scene.c','local.c','scene.o','scene.su'})
        loader=u.module(u.SOURCE/'features/options/tools/carica_text.py','rules_scene')
        code,sym=loader.load_text((tmp/'scene.o').read_bytes(),update.ADDRESS)
        code+=bytes(-len(code)%4)
        tail=u._compile(tmp,'shiny',['shiny/ui_transaction.c'],update.ADDRESS+len(code),65536-len(code),
                        {'SGP_SETTINGS_UI_SUCCESSOR':1,'SGP_SETTINGS_UI_FINAL_CHECK':sym['settings_final_check']},
                        successor=True)
        shiny=len(code)
        code+=tail['data']
        end=len(code)
        code+=bytes(-len(code)%4)
        require(len(code)<=65536 and src.read_text()==scene_source(u.SCENE_UNITS,text),'capacity or stale source')
        u.check_sources()
        return code,dict(digest=sha(code),size=len(code),shiny=shiny,end=end,unit=sha(src.read_bytes()),profile=pin,
            entries=[sym['ui_scene_'+s]-update.ADDRESS for s in ('init','main','exit')],
            callbacks=[tail['symbols']['sgp_shiny_ui_'+s] for s in ('peek','prepare','commit')],
            stack=[s.split(':')[-1] for s in (tmp/'scene.su').read_text().splitlines() if
                   any(k in s for k in ('settings_render_build','rule_','settings_apply','settings_final_check'))])
