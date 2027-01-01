/* A single transparent plane over the stock Options tiles and border. */
static void hg_arrow(UiNativeWindow16 *w,unsigned x,unsigned y,unsigned right,unsigned color,unsigned mask){
    for(unsigned n=0;n<5;n++)for(unsigned j=n;j<=8-n;j++)
        if(mask&(1u<<((y+j)>>3)))ui_pixel(w,right?x+n:x+4-n,y+j,color);
}
static void sp_chrome(SettingsPainter *p,unsigned row){
    UiNativeWindow16 *w=&p->bg->windows[p->index];
    unsigned *line=(unsigned *)w->pixels+240*row;
    unsigned mask=1u<<row;
    for(unsigned j=0;j<240;j++)line[j]=0;
    const SettingsRenderPlan *d=p->desired;
    if(d->pool_epoch==1)ui_rect(w,0,160,240,16,10,0,mask);
    if(d->view==SETTINGS_ERROR)ui_rect(w,0,20,240,136,10,2,mask);
    if(d->view==SETTINGS_EXIT_CONFIRM)ui_rect(w,168,88,64,32,10,0,mask);
    if(d->frame)ui_rect(w,16,136,200,32,10,0,mask);
    for(unsigned j=0;j<d->count;j++){
        const SettingsDrawOp *o=d->ops+j;
        if(!(sr_rows(o)&mask))continue;
        if(o->flags&HG_VALUE)hg_arrow(w,115,o->y+4,0,2,mask);
        if(o->flags&(HG_VALUE|HG_RIGHT))hg_arrow(w,224,o->y+4,1,2,mask);
        if(o->flags&HG_PICKED)hg_arrow(w,176,o->y+4,1,2,mask);
        if(o->flags&HG_NEXT)for(unsigned a=0;a<5;a++)
          if(mask&(1u<<((160+a)>>3)))for(unsigned k=a;k<=8-a;k++)ui_pixel(w,207+k,160+a,8);
    }
}
static unsigned hg_ink(const SettingsDrawOp *o){
    if(o->flags&(HG_CHOICE|HG_MESSAGE))return 2;
    if(o->flags&HG_DISABLED)return 6;
    if(o->y==0 && o->x>140)return 2;
    if(o->x>=120 && o->y>=20 && o->y<160)return 2;
    return 10;
}
