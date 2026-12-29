/* Native callback boundaries controlled by host. No temporary actor is
 * borrowed by the menu, a table of party slots or the save. */
static unsigned state, direction, x, z, map, permitted, selected, status;
static int avatar, map_system, other_map, banner;
static struct {u32 reserved[2],id;} target={{0},27}, alternate={{0},28};
static u16 last=27;
static u16 slots[][2]={{64,0},{16,0},{8,0}};
static const u16 *queues[]={slots[0],slots[1],slots[2]};
#define QUEUES queues
static unsigned room=131072;
static int start_failed, starts, destroys, appeared, effect, names, move_names;
static int held, transfer, close_count, revoke_on_delete, withdrawn;
static u16 result, bonus;
static unsigned char script[3380]={[0x80b]=12,[0x80c]=128};
static void *object;
static void init(void *field, Check *d){
    d->map=map; d->field=field; d->object=object;
    d->flags=permitted ? 0x107d : 0;
}
static unsigned check(unsigned h, Check *d){
    TEST(h<8 && d->field==&fake_field);
    if(status)return status;
    if(h==3 && map==238)return 1;
    return permitted?0:1;
}
static u16 *var(void *field,unsigned n){
    if(n==0x800d)return &last;
    TEST(field==&fake_field && (n==0x800c || n==0x8007));
    return n==0x800c?&result:&bonus;
}
static void *start(void *field,unsigned kind,void *mon,unsigned gender){
    TEST(field==&fake_field && kind==0 && gender==1 && mon);
    if(start_failed)return NULL;
    starts++;held=1;
    TEST(*(unsigned *)mon==species[selected]);
    return &banner;
}
static void destroy(void *p){
    TEST(held && p==&banner);
    held=0; destroys++;
    if(revoke_on_delete)disk_mask=0;
}
static int finished(void *p){ TEST(held && p==&banner); return appeared; }
static Task motion;
static unsigned work[21],recalls,fx,bgm,low_memory;
static unsigned memory(unsigned heap){
    TEST(heap==4 || heap==32 || heap==0 || heap==11);
    return low_memory ? 0u : heap==4 ? room : 131072u;
}
static void recall(Field *f){TEST(f==&fake_field);recalls++;}
static void sound(unsigned n){TEST(n==1612);fx++;}
static int run_bgm(Task *t){
    TEST(t==&motion && t->work==work && work[0]==0 && t->owned);
    bgm++;work[0]=2;return 0;
}
static void *new_motion(Field *field,unsigned dir,Anim *anim){
    TEST(field==&fake_field && dir==direction && anim->show==1 && !held);
    TEST(anim->mon && *(unsigned *)anim->mon==species[selected] && !anim->banner);
    transfer++;
    work[0]=selected==7 ? 0x50000 : 0;
    return work;
}
static void send_motion(Task *parent,int (*run)(Task *),void *env){
    TEST(parent==fake_field.task && env==work && run==run_bgm);
    motion=(Task){.field=&fake_field,.work=env,.parent=parent,.run=run};
    fake_field.task=&motion;
}
static void start_motion(Field *f,unsigned dir,Anim *anim){
    send_motion(f->task,run_bgm,new_motion(f,dir,anim));
}
static void release_motion(Task *parent){
    TEST(motion.parent==parent && fake_field.task==&motion);
    TEST(work[0]==(selected==7 ? 0x50002u : selected==2 ? 6u : 2u));
    TEST(!!motion.owned && !held);
    TEST(recalls==(selected==2||selected==7) && fx==(selected==6) && bgm==(selected==2));
    TEST(*(unsigned *)motion.owned==species[selected]);
    fake_field.task=parent;
    release(motion.owned);
}
static const struct Binding native={
    .surf=start_motion,.climb=start_motion,.whirlpool=start_motion,.water=new_motion,
    .water_task=run_bgm,.call=send_motion,.recall=recall,.play=sound,
};
#define BIND (&native)
#define FREE_BYTES memory
static unsigned strength(void *f,unsigned a){
    TEST(f==&fake_field && (a==2 || a==1));
    if(a==1) effect++;
    return withdrawn;
}
static int text_done(Ctx *ctx){(void)ctx;return 1;}
static int question(Ctx *ctx){
    TEST(ctx->msg->type==0 && !*ctx->pc);
    ctx->native=text_done;
    ctx->mode=2;
    return 1;
}
static int hidden,chosen,shown,unlocked_actor,already_hidden;
static int hide(Ctx *ctx){
    TEST(!hidden && !chosen && !shown);
    hidden++;
    if(already_hidden)return 0;
    ctx->native=text_done;
    return 1;
}
static int restore(Ctx *ctx){
    TEST(hidden && chosen && !shown);
    shown++;
    ctx->native=text_done;
    return 1;
}
static int unpause(Ctx *ctx){
    TEST(ctx->pc[0]==255 && !ctx->pc[1] && !transfer);
    unlocked_actor++;
    return 0;
}
static int answer(Ctx *ctx){
    TEST(hidden && !chosen && !shown);
    chosen++;
    TEST(ctx->pc[0]==12 && ctx->pc[1]==128);
    ctx->native=text_done;
    return 1;
}
static int close_box(Ctx *ctx){ (void)ctx;close_count++; return 0; }
static int name(Ctx *ctx){
    TEST(ctx->pc[0]==0 && ctx->pc[1]==species[selected]);
    names++;return 0;
}
static const unsigned moves[]={15,19,57,70,250,249,127,431};
static int move(Ctx *ctx){
    TEST(ctx->pc[0]==1 && (ctx->pc[1]|(unsigned)ctx->pc[2]<<8)==moves[selected]);
    move_names++;return 0;
}
static int message(Ctx *ctx){
    if(ctx->msg->type==0)return question(ctx);
    TEST(ctx->msg->file==211 && *ctx->pc==15);
    ctx->native=text_done;
    return 1;
}
static Command commands[768]={[0xca]=name,[0xc5]=move,[0x35]=close_box,[0x3f]=answer,
    [0x2ea]=hide,[0x2eb]=restore,[0x2ec]=answer,[0x63]=unpause};
#define INIT init
#define CHECK(h,d) check(h,d)
#define VAR var
#define AVATAR_STATE(a) state
#define DIR(a) direction
#define X(a) x
#define Z(a) z
#define GENDER(a) 1
#define START start
#define FINISHED finished
#define DESTROY destroy
#define MOVE(h) moves[h]
#define STRENGTH_ACTION strength
#define SHOW message
#define PROMPT ((const void *)script)
static unsigned searched, learned, calls, surface;
static unsigned original(void *party,unsigned move_id){
    TEST(party==&fake_field && (move_id==127 || move_id==57));
    searched++;return learned?1:255;
}
static int fallback(Ctx *ctx){(void)ctx;calls++;return 87;}
static Route entries[14];
#define SEARCH original
#define TILES(f) (surface)
#define HOOKS entries
