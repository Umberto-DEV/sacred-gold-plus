/* Three cards, six native slots each. Row numbers never escape into save data. */
enum { HG_RULE=32768, HG_COPY=33024, HG_VALUE=1, HG_RIGHT=2, HG_DISABLED=4,
       HG_TITLE=8, HG_MESSAGE=16, HG_NEXT=32, HG_CHOICE=64, HG_PICKED=128 };
static unsigned hg_pages(const SettingsState *s){
    unsigned row=hg_help_row(s);
    if(row==HG_HELP_METHOD)return 1;
    return row<21 ? hg_txt[row+1]-hg_txt[row] : 0;
}
static unsigned hg_words(unsigned id,unsigned short *out,unsigned capacity){
    if(id<HG_COPY)return rule_text(id-HG_RULE,out,capacity);
    unsigned no=id-HG_COPY;
    if(no>=hg_txt[23]*2u)return 0;
    const unsigned char *src=hg_txt+24+no*2;
    src=hg_txt+(src[0]|src[1]<<8);
    unsigned n=0;
    while(n<capacity){
        unsigned x=*src++;
        if(!x){out[n]=65535;return n+1;}
        out[n++]=(unsigned short)(x+HG_OFFSET);
    }
    return 0;
}
static unsigned hg_line(SettingsRenderPlan *p,const SettingsRenderRequest *r,
                        unsigned id,unsigned x,unsigned y,unsigned w,unsigned flags,unsigned center){
    id=hg_label(id);
    unsigned n=0,width=0,l;
    if(id>=HG_RULE){
        unsigned short words[48];
        n=hg_words(id,words,48);
        if(n==1 && (flags&HG_MESSAGE))return 1;
        if(n<2 || n>48 || words[n-1]!=65535)return 0;
        for(unsigned j=0;j+1<n;j++){
            unsigned g=words[j];if(!g || g>509 || !r->catalog->widths[g-1])return 0;
            width+=r->catalog->widths[g-1];
        }
    }else if(!sr_measure(r->catalog,id,1,&n,&width,&l))return 0;
    if(width>w)return 0;
    SettingsDrawOp *o=sr_op(p,id>=HG_RULE?SETTINGS_DRAW_PREVIEW:SETTINGS_DRAW_TEXT,
           id,x+(center?((w-width)>>1):0),y,width,16,flags,255);
    if(!o)return 0;
    o->units=n;
    if(id>=HG_RULE){o->offset=p->pool_used;p->pool_used+=n*2;}
    return 1;
}
static unsigned hg_pair(SettingsRenderPlan *p,const SettingsRenderRequest *r,
    unsigned i,unsigned left,unsigned right,unsigned flags){
    unsigned y=20+24*i;
    return hg_line(p,r,left,1,y,107,0,0) &&
           hg_line(p,r,right,124,y,96,flags,1);
}
static inline __attribute__((always_inline)) unsigned hg_row(SettingsRenderPlan *p,const SettingsRenderRequest *r,unsigned i,unsigned row){
    const SettingsState *s=r->state;
    unsigned flags=rule_enabled(s,row)?HG_VALUE:HG_DISABLED;
    if(row<14){
        unsigned value=row==SETTINGS_NPC ? HG_COPY+2*hg_txt[22]+7+s->draft.plus.npc :
                                          sr_value_id(row,sr_current(s,row));
        if(row==13){
            if(flags==HG_VALUE)flags=HG_RIGHT;
            if(s->draft.shiny.search)value=SGP_UI_VALUE_PENDING;
        }
        return hg_pair(p,r,i,SGP_UI_ROW_TEXT+row,value,flags);
    }
    unsigned v=rule_choice(s,row);
    unsigned value=row==14?(v==2?53:v?10:9):row==15?(v?10:11):
        row==16?46+v:row==17?12+v:row==18?(v?16:12):row==19?(v?18:17):(v?19:12);
    return hg_pair(p,r,i,HG_RULE+(row==16?45:3+rule_cursor(row)),HG_RULE+value,flags);
}
static unsigned hg_dialog(SettingsRenderPlan *p,const SettingsRenderRequest *r){
    const SettingsState *s=r->state;
    unsigned ask=s->view==SETTINGS_EXIT_CONFIRM;
    if(!ask && s->choice>=hg_pages(s))return 0;
    unsigned row=hg_help_row(s);
    unsigned page=ask?hg_txt[21]:row==HG_HELP_METHOD?hg_txt[22]+2:hg_txt[row]+s->choice;
    unsigned id=HG_COPY+2*page;
    unsigned more=!ask && s->choice+1u<hg_pages(s);
    p->frame=s->draft.native.frame+1;
    SettingsDrawOp *o=sr_op(p,SETTINGS_DRAW_FRAME,0,0,128,240,48,more?HG_NEXT:0,255);
    if(!o)return 0;
    o->choice=p->frame-1;
    if(!hg_line(p,r,id,16,136,192,HG_MESSAGE,0) ||
       !hg_line(p,r,id+1,16,152,192,HG_MESSAGE,0))return 0;
    if(ask)for(unsigned j=0;j<2;j++)
        if(!hg_line(p,r,HG_COPY+2*hg_txt[22]+2+j,190,88+16*j,36,
             HG_CHOICE+(s->choice==j?HG_PICKED:0),0))return 0;
    return 1;
}
static unsigned sr_build(SettingsRenderPlan *p,const SettingsRenderRequest *r,const unsigned short *a){
    const SettingsState *s=r->state;
    unsigned page=hg_page(s->row), first=hg_window(s);
    unsigned view=s->view,search=view==SETTINGS_SEARCH || (view==SETTINGS_INFO && s->info_origin==SETTINGS_SEARCH);
    unsigned popup=view==SETTINGS_INFO || view==SETTINGS_EXIT_CONFIRM;
    p->magic=SETTINGS_RENDER_MAGIC;p->identity=r->catalog->identity;p->pool_epoch=r->pool_epoch;p->view=view;
    unsigned title=HG_COPY+2*hg_txt[22];
    if(!hg_line(p,r,title,5,0,122,HG_TITLE,0) ||
       !hg_line(p,r,title+1,146,0,94,HG_TITLE,1))return 0;
    /* Include pending style changes in the dirty test even if rapid paging
       returns to a sheet without either setting. The title is always present. */
    p->ops[0].choice=(s->draft.native.frame<<3)|s->draft.plus.npc;
    unsigned slots=popup?5:6;
    if(view==SETTINGS_ERROR){
        unsigned id=s->rules.cursor;
        if(id>=40 && id<=43)return hg_line(p,r,HG_RULE+id,4,44,232,HG_MESSAGE,1);
        return sr_text(p,r->catalog,SGP_UI_ERROR_OWNER,4,44,232,7,HG_MESSAGE,255);
    }
    if(view==SETTINGS_SELECTOR){
        unsigned count=settings_selector_count(s);
        p->first=sr_window(r->selector_first,s->selector_cursor,count,6);
        for(unsigned i=0;i<6 && i+p->first<count;i++){
            unsigned j=i+p->first,val=settings_selector_value(s,j);
            if(!hg_pair(p,r,i,s->selector_row==SETTINGS_TARGET?SGP_UI_STATUS_POKEMON:SGP_UI_STATUS_METHOD,
                  sr_value_id(s->selector_row,val),j==s->selector_cursor?HG_VALUE:0))return 0;
        }
    }else if(search){
        for(unsigned i=0;i<slots;i++){
            if(i<2){
                unsigned row=i?SETTINGS_SELECTOR_METHOD:SETTINGS_TARGET;
                if(!hg_pair(p,r,i,i?SGP_UI_STATUS_METHOD:SGP_UI_STATUS_POKEMON,
                  sr_value_id(row,sr_current(s,row)),settings_row_enabled(s,i?SETTINGS_SEARCH_PRO:SETTINGS_TARGET)?HG_VALUE:HG_DISABLED))return 0;
            }else if(i==2){
                if(!hg_line(p,r,SGP_UI_ACTION_PREPARE,4,68,227,settings_can_prepare(s)?HG_RIGHT:HG_DISABLED,1))return 0;
            }else{
                unsigned n=i==3?s->snapshot.shiny.chain:i==4?1:settings_effective_charge(s);
                unsigned den=i==4?s->snapshot.shiny.denominator:i==5?40:0,y=20+i*24;
                if(!hg_line(p,r,SGP_UI_STATUS_SUCCESSES+i-3,4,y,124,0,0) ||
                   !sr_num(p,r->catalog,a,n,den,i!=3,142,y,86,0,255))return 0;
            }
        }
    }else{
        for(unsigned i=0;i<slots;i++){
            unsigned row=rule_row(s,first+i);
            if(row>=21 || hg_page(row)!=page)break;
            if(view==SETTINGS_EXIT_CONFIRM && i>=3){
                unsigned label=row<14 ? SGP_UI_ROW_TEXT+row:HG_RULE+(row==16?45:3+rule_cursor(row));
                if(!hg_line(p,r,label,1,20+24*i,107,0,0))return 0;
            }else if(!hg_row(p,r,i,row))return 0;
        }
    }
    if(popup)return hg_dialog(p,r);
    if(s->notice>0 && s->notice<=6){
        unsigned k=s->notice;
        return hg_line(p,r,k==1?99:k==2?100:k==3?103:k==4?102:k==5?101:104,4,160,232,HG_TITLE,1);
    }
    if(p->pool_epoch!=1)return 1;
    return hg_line(p,r,SGP_UI_TITLE,45,160,97,HG_MESSAGE,1) &&
           hg_line(p,r,SGP_UI_VERSION,147,160,52,HG_MESSAGE,0);
}
