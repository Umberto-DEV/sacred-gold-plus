"""Challenge uses the same scene, walking controls and shortcuts as the base build."""
from pathlib import Path
from sgp131.rules137.settings import variant as base
from sgp131.rules137.settings.variant import patch, render_header

D = Path(__file__).resolve().parent
PROFILE = D.parent/'rules_profile.h'


def controller():
    return patch(base.controller(),
        (str(base.PROFILE), str(PROFILE)),
        ('changed&95u', 'changed&223u'),
        ('(r->page==2 || (r->temp&64))',
         '((r->page==2 || (r->temp&RULES_CUSTOM)) && !(r->temp&RULES_CHALLENGE))'))


def owners():
    # The byte spans all of 0..255. Recheck the tag in live SaveData and
    # compare the stored starter bit (never the temporary override).
    return patch(base.owners(),
        ('if(s->rules.value>127)return 0; ', ''),
        ('delta&95u', 'delta&223u'),
        (' || after>127', ''),
        ('(after&72)==72 && !(rules_effective(raw)&8)',
         'rules_ev_off(after) && !(rules_effective(raw)&8)'))


def render(text):
    return patch(base.render(text),
        ('s->rules.value>127 || ', ''),
        ('s->rules.temp>127 || ', ''),
        ('if(id<45)return RULE_TEXT(id,out,capacity);\n    if(id>=53)return 0;',
         'if(id<45 || id>=53)return RULE_TEXT(id<45?id:id-8,out,capacity);'),
        ('''    if(i && i<5 && !(v&64)){flags=SETTINGS_DRAW_DISABLED; v=0;}''',
         '''    unsigned label=i==PACE_CURSOR?45:3+i;
    if(i && i<5 && !rules_custom(v)){
        flags=SETTINGS_DRAW_DISABLED;
        if(v&RULES_CHALLENGE){
            if(i==2 || i==4)label=53+i/2;
            v=31;
        }else v=0;
    }'''),
        ('!i?(v&64?10:9)', '!i?(v&RULES_CHALLENGE?53:v&64?10:9)'),
        ('rule_label(p,r,i==PACE_CURSOR?45:3+i,', 'rule_label(p,r,label,'),
        ('if(!rule_label(p,r,tip && s->page==2?25:1,4,0,0))',
         '''unsigned challenge=s->cursor<5 && (s->temp&RULES_CHALLENGE);
    if(!rule_label(p,r,challenge?56:tip && s->page==2?25:1,4,0,0))'''),
        ('unsigned help=tip?26:20+s->cursor;', 'unsigned help=challenge?57:tip?26:20+s->cursor;'))


def scene_source(units,text):
    replacements = [(base.controller(), controller())]
    if 'settings-ui/owners.c' in units:
        replacements.append((base.owners(), owners()))
    if 'settings-ui/render.c' in units:
        replacements.append((base.render(text), render(text)))
    checks = '''
_Static_assert(__builtin_offsetof(SettingsApp,model)==0x5a4 &&
               __builtin_offsetof(SettingsApp,model.snapshot.rule_word)==0x64c &&
               __builtin_offsetof(SettingsApp,model.dirty_fields)==0x674 &&
               __builtin_offsetof(SettingsApp,model.rules)==0x678 &&
               __builtin_offsetof(SettingsApp,model.row)==0x67c &&
               __builtin_offsetof(SettingsApp,model.view)==0x684 &&
               __builtin_offsetof(SettingsApp,model.choice)==0x689, "settings layout");
'''
    return patch(base.scene_source(units,text), *replacements)+checks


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
        from sgp131.rules137.settings.limited import internalize
        opt=tmp/'local.c'
        from sgp131.rules137.settings.footer import compact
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
