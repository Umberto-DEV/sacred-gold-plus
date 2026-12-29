#ifndef PACE_TEXT
#define PACE_TEXT ((const unsigned short *)0x023CF500u)
#endif

/* The eight pace strings are immutable 48-unit records including EOS.
 * The existing 45 strings continue to use the New Game text decoder. */
static unsigned rule_text(unsigned id,unsigned short *out,unsigned capacity) {
    if(id<45)return RULE_TEXT(id,out,capacity);
    if(id>=53)return 0;
    unsigned line=id-45;
    __asm__ volatile("" : "+r"(line)); /* Keep the bank address as a literal. */
    const unsigned short *p=PACE_TEXT+48*line;
    for(unsigned n=0;n<capacity && n<48;n++)
        if((out[n]=p[n])==65535)return n+1;
    return 0;
}

static unsigned rule_label(SettingsRenderPlan *p,const SettingsRenderRequest *r,unsigned id,
                           unsigned y,unsigned right,unsigned flags) {
    unsigned short t[48];
    unsigned n=rule_text(id,t,48),w=0;
    if(n<2 || n>48 || t[n-1]!=65535)return 0;
    for(unsigned i=0;i<n-1;i++){
        unsigned g=t[i];
        if(!g || g>509 || !r->catalog->widths[g-1])return 0;
        w+=r->catalog->widths[g-1];
    }
    if(w>(right?96u:216u))return 0;
    SettingsDrawOp *o=sr_op(p,SETTINGS_DRAW_PREVIEW,32768+id,right?222-w:12,y,w,16,flags,y<36 || y>=156?255:14);
    if(!o)return 0;
    o->offset=p->pool_used;
    o->units=n;
    p->pool_used+=n*2;
    return 1;
}
static unsigned rule_pair(SettingsRenderPlan *p,const SettingsRenderRequest *r,
                          unsigned i,unsigned y,unsigned selected,unsigned sheet){
    const SettingsState *s=r->state;
    unsigned v=sheet?s->rules.temp:s->rules.value;
    unsigned raw,flags=selected?SETTINGS_DRAW_SELECTED:0;
    if(i!=PACE_CURSOR && !rules_decode(s->snapshot.rule_word,&raw))flags|=SETTINGS_DRAW_DISABLED;
    if(i && i<5 && !(v&64)){flags=SETTINGS_DRAW_DISABLED; v=0;}
    unsigned id=i==PACE_CURSOR?46+(sheet?v:s->draft.plus.pace):i==5?(v&32?10:11):!i?(v&64?10:9):i==1?12+(v&(s->snapshot.starter_open?3:2)):
        i==2?(v&4?16:12):i==3?(v&8?18:17):(v&16?19:12);
    if(selected && !sr_op(p,SETTINGS_DRAW_BAND,0,4,y,232,20,flags,14))return 0;
    if(!rule_label(p,r,i==PACE_CURSOR?45:3+i,y+2,0,flags) || !rule_label(p,r,id,y+2,1,flags))return 0;
    SettingsDrawOp *o=&p->ops[p->count-1];
    if(o[-1].x+o[-1].w+6>o->x)return 0;
    return sheet || sr_op(p,SETTINGS_DRAW_ACTION,0,228,y+6,6,8,flags,14);
}
static unsigned rule_sheet(SettingsRenderPlan *p,const SettingsRenderRequest *r){
    const RuleSession *s=&r->state->rules;
    p->first=r->first;
    unsigned tip=s->cursor==1 && !r->state->snapshot.starter_open;
    if(!rule_label(p,r,tip && s->page==2?25:1,4,0,0))return 0;
    if(s->page>=2){
        if(!sr_footer(p,r->catalog,SGP_UI_FOOTER_INFO))return 0;
        if(s->page==3)return rule_label(p,r,44,20,0,0);
    }else if(!rule_label(p,r,27,156,0,SETTINGS_DRAW_HEADING))return 0;
    if(s->cursor>=5){
        unsigned pace=s->cursor==PACE_CURSOR,custom=s->temp&32;
        for(unsigned j=0;j<(custom && s->page==1?5u:4u);j++){
            unsigned id=pace?49+j:custom?(s->page==2 && j==3?39:34+j):30+j;
            if(!rule_label(p,r,id,38+20*j,0,0))return 0;
        }
        return rule_pair(p,r,s->cursor,136,1,1);
    }
    unsigned help=tip?26:20+s->cursor;
    if(!rule_label(p,r,help,20,0,0))return 0;
    for(unsigned i=0;i<5;i++)
        if(!rule_pair(p,r,i,36+20*i,i==s->cursor,1))return 0;
    return 1;
}
