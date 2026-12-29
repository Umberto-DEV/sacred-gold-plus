#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define HM_HOST
#include "abi.h"

#define EXPECT(x) do { if(!(x)) { fprintf(stderr,"line %d: %s\n",__LINE__,#x); exit(1); } } while(0)
static Field field;
static Task task;
static Menu menu;
static View view;
static App app;
static Gear gear;
static Flight flight;
static Use use;
static u32 mode, map, posture, origin, origin_z, seen, denied, spawn, fail;
static int maps, bags, party, actors, drops, frees, resumes, recalls, land, original;
static int bird, user, teaching, marked, active, secondary, ready;
#define READY() ready
static u8 choices[5];
static const Point points[27]={{44,2,5,10,0x21},{1,1,31,7,0x22},
                               {58,5,28,6,0x11},{30,33,28,7,0x21},{104,4,25,8,0x11}};
#define LABEL (&bird)
#define POINTS points
#define RULES() mode
#define STATE(a) (*(u32 *)(a))
#define X(a) origin
#define Z(a) origin_z
#define SPAWN(m) ((m)?spawn:0u)
#define SEEN(s,f) ((s)==&user && seen==(f))
static int original_bag(Task *t) { EXPECT(t==&task); return 0; }
static int original_party(Task *t) { EXPECT(t==&task); return 0; }
#define BAG_RETURN original_bag
#define PARTY_RETURN original_party
#define ORIGINAL(u,d) do {EXPECT((u)==&use && (d)==&menu.check); ++original;} while(0)
#define CHECK(d) (EXPECT_CHECK(d))
static int EXPECT_CHECK(Check *d) { EXPECT(d->map==map && d->field==&field); return denied; }
static void DRAW(App *a,u8 *list) {
    EXPECT(a==&app && list==choices && list[0]==0 && list[4]==11);
    marked=list[3]==12 && a->label[12]==LABEL;
}
static int GIVE(App *a) { a->view->action=2; return 37; }
static void *ALLOC(u32 h,u32 n) { EXPECT(h==11 && n==sizeof flight); return fail==1?NULL:&flight; }
static void FREE(void *p) { EXPECT(p==&flight || p==&view || p==&gear); frees++; }
static Gear *OPEN_MAP(Field *f,int kind) {
    EXPECT(f==&field && !kind);
    gear.x=secondary?28*32:origin;
    gear.z=secondary?6*32:origin_z;
    maps++;
    return &gear;
}
static View *OPEN_BAG(Field *f,ItemCheck *item) {
    EXPECT(f==&field && item==&menu.item); bags++; return &view;
}
static void *OPEN_PARTY(Field *f, Check *d,u32 slot) {
    EXPECT(f==&field && d==&menu.check && slot==5); party++; return &user;
}
static void *ACTOR(Field *f,u32 hm) {
    EXPECT(f==&field && hm==1 && gear.yes==1); actors++;
    if(fail==2) return NULL;
    if(fail==3) denied=1;
    return &bird;
}
static void RELEASE(void *p) { if(p) { EXPECT(p==&bird && !active); drops++; } }
static void RELOAD(Field *f) { EXPECT(f==&field && gear.yes); }
static void UNPAUSE(void *mgr) { EXPECT(mgr==&user); resumes++; }
static void RECALL(Field *f) { EXPECT(f==&field); recalls++; }
static int unused(App *a) { EXPECT(a==&app); return ++teaching; }
static int NATIVE(Task *t) {
    Flight *e=t->work;
    EXPECT(e==&flight && e->field==&field && !e->follower && e->mon==&bird && drops==0);
    EXPECT(e->destination==gear.destination && e->x==32*gear.col+16 && e->y==32*gear.row+16);
    switch(e->state) {
    case 0: e->state=1; break;
    case 4: e->state=5; break;
    case 5: active=1; e->state=6; break;
    case 6: active=0; land++; FREE(e); t->work=&user; t->run=NULL; break;
    default: EXPECT(0);
    }
    return 0;
}
#include "fly.c"

static void reset(void) {
    maps=bags=party=actors=drops=frees=resumes=recalls=land=original=0;
    marked=teaching=active=secondary=0;
    mode=32; map=99; posture=denied=fail=0; seen=2; origin=150; origin_z=327; spawn=ready=1;
    memset(&flight,0xaa,sizeof flight);
    field=(Field){.save=&user,.location=&map,.task=&task,.avatar=&posture,.unused={[6]=&user}};
    task=(Task){.field=&field,.work=&menu};
    menu=(Menu){.next=BAG_RETURN,.args=&view,.state=5,.check={.map=map,.field=&field},
                .item={.map=map,.field=&field}};
    view=(View){.save=&user,.check=&menu.item,.item=421,.pocket=3,.pockets={[3]={.id=3}}};
    app=(App){.view=&view,.label={[12]=&user},.action={unused}};
    memcpy(choices,(u8[]){0,255,255,255,11},5);
    gear=(Gear){.save=&user,.map=map,.yes=1,.destination=44,.col=5,.row=11};
    use=(Use){&task,5,1};
}
static void draw(int allow) {
    Callback before=menu.next;
    fly_draw(&app,choices);
    EXPECT(marked==allow);
    EXPECT(app.label[12]==&user && app.action[0]==unused && app.action[0](&app)==1);
    EXPECT(menu.next==before && !maps);
}
static void begin(int from_party) {
    if(from_party) { menu.next=PARTY_RETURN; fly_use(&use,&menu.check); }
    else {
        draw(1); EXPECT(app.action[3] && app.action[3](&app)==37);
        EXPECT(view.action==6 && menu.next!=BAG_RETURN);
        menu.next(&task);
    }
    EXPECT(maps==1 && menu.args==&gear && actors==0 && menu.state==5);
}
static void complete(void) {
    menu.next(&task);
    EXPECT(actors==1 && menu.args==&flight && menu.state==12);
    task.run=menu.next; task.work=menu.args;
    for(int i=0;i<8 && task.run;i++) task.run(&task);
    EXPECT(land==1 && drops==1 && recalls==(posture==0) && !resumes && !active);
}
int main(void) {
    reset(); draw(1);
    reset(); mode=0; draw(0); fly_use(&use,&menu.check); EXPECT(original==1 && !maps);
    reset(); view.item=420; draw(0);
    reset(); view.mode=1; draw(0);
    reset(); view.pocket=8; draw(0);
    reset(); view.pockets[3].id=1; draw(0);
    reset(); menu.next=original_party; draw(0);
    reset(); menu.args=NULL; draw(0);
    reset(); view.check=NULL; draw(0);
    reset(); denied=2; draw(0);
    reset(); choices[3]=12; app.action[3]=unused; draw(0); EXPECT(app.action[3]==unused);
    reset(); draw(1); denied=1; EXPECT(app.action[3](&app)==28 && !maps);
    reset(); draw(1); EXPECT(app.action[3](&app)==37);
    view.action=0; menu.next(&task); EXPECT(bags==1 && !maps && !actors);
    reset(); draw(1); EXPECT(app.action[3](&app)==37);
    view.item=422; menu.next(&task); EXPECT(bags==1 && !maps && !actors);
    for(int src=0;src<2;src++) {
        for(int i=0;i<14;i++) {
            reset(); begin(src);
            switch(i) {
            case 0: gear.yes=0; break;
            case 1: seen=1; break;
            case 2: gear.destination=1;gear.col=31;gear.row=7;seen=1; break;
            case 3: denied=1; break;
            case 4: gear.col=261; break;
            case 5: map++; break;
            case 6: mode=0; break;
            case 7: spawn=0; break;
            case 8: fail=2;break;
            case 9: fail=3;break;
            case 10: gear.save=NULL;break;
            case 11: gear.yes=2;break;
            case 12: /* Johto at launch, then forged Indigo to allow Kanto. */
                gear.x=28*32; gear.z=6*32; gear.destination=1; gear.col=32; gear.row=8; seen=1; break;
            case 13: /* Even a shared destination cannot authorize a different origin. */
                gear.x=31*32; gear.z=7*32; gear.destination=58; gear.col=28; gear.row=6; seen=5; break;
            }
            menu.next(&task);
            EXPECT(party==src && bags==!src && !land && !active && drops==(i==9));
            EXPECT(actors==(i==8 || i==9) && frees==3-src);
            EXPECT(menu.next==(src?PARTY_RETURN:BAG_RETURN));
        }
        for(int state=0;state<3;state++) {
            reset(); posture=state; begin(src); complete();
        }
    }
    reset(); begin(0); gear.destination=30;gear.col=28;gear.row=7;seen=33;complete();
    reset(); begin(0); gear.destination=58;gear.col=28;gear.row=6;seen=5;complete();
    reset(); begin(0); gear.destination=104;gear.col=25;gear.row=8;seen=4;complete();
    /* Primary map at Indigo. On a secondary map the Pokégear legitimately
     * starts at its special spawn even when the local avatar is elsewhere. */
    reset(); origin=28*32; origin_z=6*32; begin(1);
    gear.destination=1; gear.col=32; gear.row=8; seen=1; complete();
    reset(); secondary=1; begin(0);
    gear.destination=1; gear.col=32; gear.row=8; seen=1; complete();
    reset(); fail=1; fly_use(&use,&menu.check); EXPECT(!maps && party==1 && !actors);
    for(int i=0;i<4;i++) {
        reset(); begin(0); menu.next(&task); task.run=menu.next;task.work=menu.args;
        task.run(&task);
        if(i==0) seen=1;
        if(i==1) flight.destination=58; /* valid spawn, unrelated visited bit */
        if(i==2) ready=0; /* insufficient heap after RELOAD */
        if(i==3) flight.point=27;
        EXPECT(task.run(&task)==1);
        EXPECT(!land && !recalls && resumes==1 && drops==1);
    }
    return 0;
}
