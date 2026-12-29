#include <stdio.h>
#include <assert.h>
#include <string.h>
int main(void){
    SettingsSnapshot x={0};
    SettingsState s;
    x.editable_rows=SETTINGS_ALL_ROWS;
    settings_init(&s,&x);
    s.row=14;
    assert(sr_state(&s));
    unsigned char widths[509];
    memset(widths,6,sizeof(widths));
    SettingsRenderCatalog c={.widths=widths,.identity=1};
    SettingsRenderRequest r={.state=&s,.catalog=&c,.pool_bytes=352,.pool_epoch=2};
    unsigned high=0;
    for(lang=0;lang<5;lang++)for(unsigned v=0;v<128;v++)
    for(unsigned i=0;i<6;i++)for(unsigned open=0;open<2;open++)for(unsigned page=1;page<=3;page++){
        s.row=i==5?15:14;
        s.rules=(RuleSession){v,v,i,page};
        s.snapshot.starter_open=open;
        assert(sr_state(&s));
        SettingsRenderPlan p={0};
        assert(sr_build(&p,&r,NULL));
        assert(sr_plan(&p));
        if(high<p.pool_used)high=p.pool_used;
        assert(p.count>=2 && p.pool_used<=r.pool_bytes);
        unsigned details=0;
        for(unsigned j=0;j<p.count;j++){
            SettingsDrawOp *o=p.ops+j;
            if(o->kind==SETTINGS_DRAW_PREVIEW){
                unsigned short buf[64];
                assert(o->id>=32768 && mock(o->id-32768,buf,64)==o->units);
                assert(o->offset+o->units*2u<=p.pool_used);
                if(o->id>=32768+34 && o->id<=32768+39)details|=1u<<(o->id-32768-34);
            }
        }
        if(i==5 && (v&32) && page<3)assert(details==(page==1?31:39));
        if(page==3)assert(p.pool_used>2*(mock(44,(unsigned short[64]){0},64)+mock(1,(unsigned short[64]){0},64)));
    }
    printf("max pool %u\n",high);
    s.row=16;
    assert(!sr_state(&s));
}
