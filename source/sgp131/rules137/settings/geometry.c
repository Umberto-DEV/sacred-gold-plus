#include <stdio.h>
#include <assert.h>
#include <string.h>
int main(void){
    static unsigned data[32768];
    unsigned char widths[509];
    unsigned pool[90],high=0,count=0,bytes;
    assert(fread(widths,1,sizeof(widths),stdin)==509 && fread(text,1,sizeof(text),stdin)==sizeof(text));
    assert(fread(walking,1,sizeof(walking),stdin)==sizeof(walking));
    bytes=fread(data,1,sizeof(data),stdin);
    SettingsRenderCatalog c={data,bytes,data[24],data[25],widths,509,1};
    SettingsRenderPlan p;
    SettingsSnapshot x={0};
    SettingsState s;
    x.editable_rows=SETTINGS_ALL_ROWS;
    x.shiny.available=1;
    pool[0]=pool[89]=0x12345678;
    SettingsRenderRequest r={&s,&c,&p,sizeof(p),pool+1,352,1,0,0,0};
    for(unsigned speed=0;speed<3;speed++)
    for(unsigned mode=0;mode<2;mode++)for(unsigned v=0;v<=128;v++){
        x.rule_word=v==128?~0u:rules_encode(v);
        x.plus.pace=speed;
        x.shiny.mode=mode;
        settings_init(&s,&x);
        for(unsigned j=0;j<settings_visible_rows(&s)+3;j++){
            s.row=rule_row(j);
            unsigned last=s.row<14?0:s.row==14?20:s.row==15?4:6;
            for(unsigned k=0;k<=last;k++){
                if(k && s.row==PACE_ROW){
                    s.rules.page=1+(k-1)%2;
                    s.rules.cursor=PACE_CURSOR;
                    s.rules.temp=(k-1)/2;
                }else if(k){
                    s.rules.temp=s.rules.value;
                    s.rules.page=v==128?3:1+(k-1)%2;
                    s.rules.cursor=s.row==15?5:(k-1)/4;
                    s.snapshot.starter_open=(k-1)/2%2;
                }
                if(!settings_render_build(&r) || !sr_plan(&p)){
                    fprintf(stderr,"mode=%u v=%u row=%u k=%u first=%u\n",mode,v,s.row,k,r.first);
                    return 1;
                }
                assert(pool[0]==0x12345678 && pool[89]==0x12345678);
                if(p.pool_used>high)high=p.pool_used;
                unsigned selected=0;
                for(unsigned i=0;i<p.count;i++){
                    SettingsDrawOp *o=p.ops+i;
                    if(o->kind==SETTINGS_DRAW_BAND)selected++;
                    if(o->kind==SETTINGS_DRAW_PREVIEW){
                        unsigned short *q=(unsigned short *)(pool+1)+o->offset/2;
                        assert(o->units>1 && o->offset+o->units*2u<=p.pool_used && q[o->units-1]==65535);
                    }
                }
                assert(selected==(unsigned)(s.rules.page!=3));
                count++;
                r.first=p.first;
            }
            s.rules.page=0;
        }
    }
    printf("%u %u\n",count,high);
}
