#include <assert.h>
#include <string.h>

/* Check each generated text run against the resident bank, including the
 * non-contiguous numbering around the eight Andatura strings. */
static void verify_sheet(const SettingsRenderPlan *p, const SettingsState *s) {
    unsigned seen=0, lines=0, v=s->rules.temp;
    if(!s->rules.page || s->rules.page==3)return;
    for(unsigned i=0;i<p->count;i++) {
        const SettingsDrawOp *o=p->ops+i;
        if(o->kind!=SETTINGS_DRAW_PREVIEW)continue;
        assert(o->id>=32768);
        unsigned id=o->id-32768;
        unsigned short got[48],want[48];
        unsigned n=rule_text(id,got,48);
        assert(n==o->units && n>=2 && n<=48);
        if(id>=45 && id<53) {
            assert(!memcmp(got,walking+(id-45)*48,n*2));
        } else {
            assert(n==rules_text(id<45?id:id-8,want,48));
            assert(!memcmp(got,want,n*2));
        }
        if(s->row==15 && o->y==138) {
            assert(!(o->flags&SETTINGS_DRAW_DISABLED));
            assert(id==(o->x==12?8:(v&32)?10:11));
            lines++;
        }
        if(s->row==16 && o->y==138) {
            assert(!(o->flags&SETTINGS_DRAW_DISABLED));
            assert(id==(o->x==12?45:46+v));
            lines++;
        }
        if(s->row!=14)continue;
        if(o->y==4 || o->y==20) {
            if(v>=128)assert(id==(o->y==4?56:57));
            else assert(id<45);
            lines++;
        } else if(o->y>=38 && o->y<=118) {
            unsigned row=(o->y-38)/20;
            unsigned label=row+3;
            assert(!(seen & (1u<<(2*row+(o->x!=12)))));
            seen|=1u<<(2*row+(o->x!=12));
            if(v>=128 && row==2)label=54;
            if(v>=128 && row==4)label=55;
            if(o->x==12)assert(id==label);
            else if(row==0)assert(id==(v>=128?53:v>=64?10:9));
            else if(v>=128) {
                unsigned expected[]={53,s->snapshot.starter_open?15u:14u,16,18,19};
                assert(id==expected[row]);
            }
            assert(!!(o->flags&SETTINGS_DRAW_DISABLED)==(row && (v<64 || v>=128)));
        }
    }
    assert(lines==2 && (s->row!=14 || seen==1023));
}
