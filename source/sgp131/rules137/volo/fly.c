#include "abi.h"
#ifndef HM_HOST
#include "native.h"
#endif

enum { CUSTOM=32, WAIT_APP=5, RESTORE=12, FLY_RESULT=6, CLOSE_MENU=28, MOVE=12, BAG_SLOT=255 };

static int allowed(Field *f,u32 map) {
    if(!(RULES()&CUSTOM) || !f->location || *f->location!=map || !f->avatar)
        return 0;
    /* CheckFly consumes only mapId and fieldSystem. Field overlays are off. */
    Check check;
    check.map=map;
    check.field=f;
    return CHECK(&check)==0;
}

static int current(Flight *e) {
    Field *f=e->field;
    return f->save==e->save && allowed(f,e->map) &&
           STATE(f->avatar)==e->posture && X(f->avatar)==e->start_x &&
           Z(f->avatar)==e->start_z && e->point<27 &&
           POINTS[e->point].map==e->destination &&
           SEEN(e->save,POINTS[e->point].flag) && SPAWN(e->destination);
}

/* Match Pokégear's active region and its two shared-border markers. */
static int region(u32 x,u32 y) {
    if(x<=21 || (x==25 && y==8)) return 2;
    return x==28 && (y==6 || (y>=9 && y<=12));
}

static int destination(Flight *e,Gear *g) {
    if(g->yes!=1 || g->save!=e->save || g->map!=e->map || !g->destination)
        return 0;
    int here=e->origin;
    if(here!=region(g->x>>5,g->z>>5)) return 0;
    u32 x=g->col,y=g->row;
    if(here!=1 && !(x==28 && (y==6 || y==7)) && here!=region(x,y))
        return 0;
    for(unsigned i=0;i<27;i++){
        const Point *p=POINTS+i;
        if(x-p->x>=(p->extent&15u) || y-p->y>=(u32)(p->extent>>4)) continue;
        if(p->map!=g->destination) return 0;
        e->destination=p->map;
        e->point=i;
        e->x=32*x+16;
        e->y=32*y+16;
        return current(e);
    }
    return 0;
}

/* Native state 0 waits for the real follower. Replace state 1 only: no party
 * lookup, no follower bonus, no extra cry. State 4 starts normal takeoff. */
static int depart(Task *t) {
    Flight *e=t->work;
    void *mon=e->mon;
    if(e->state==1) {
        if(!current(e) || !READY()) {
            RELEASE(mon);
            FREE(e);
            UNPAUSE(t->field->unused[6]);
            return 1;
        }
        if(e->posture!=1 && e->posture!=2)
            RECALL(e->field);
        e->state=4;
        return 0;
    }
    int result=NATIVE(t);
    /* JumpTask_FlyWarp has destroyed the cut-in and freed e at this point. */
    if(t->run!=depart) RELEASE(mon);
    return result;
}

static void resume(Task *t,u32 slot) {
    Menu *m=t->work;
    if(slot!=BAG_SLOT) {
        m->args=OPEN_PARTY(t->field,&m->check,slot);
        m->next=PARTY_RETURN;
    } else {
        m->args=OPEN_BAG(t->field,&m->item);
        m->next=BAG_RETURN;
    }
}

static int selected(Task *t) {
    Menu *m=t->work;
    Flight *e=m->extra;
    Gear *g=m->args;
    m->extra=0;
    void *mon=destination(e,g)?ACTOR(t->field,1):0;
    FREE(g);
    if(!mon || !current(e)) {
        u32 slot=e->slot;
        RELEASE(mon);
        FREE(e);
        resume(t,slot);
    } else {
        e->state=e->follower=0;
        e->mon=mon;
        RELOAD(t->field);
        m->next=depart;
        m->args=e;
        m->state=RESTORE;
    }
    return 0;
}

static void launch(Task *t,u32 slot) {
    Field *f=t->field;
    Menu *m=t->work;
    Flight *e=allowed(f,m->check.map)?ALLOC(11,sizeof(Flight)):0;
    if(!e) {
        resume(t,slot);
        return;
    }
    e->field=f;
    e->save=f->save;
    e->map=m->check.map;
    e->slot=slot;
    e->posture=STATE(f->avatar);
    e->start_x=X(f->avatar);
    e->start_z=Z(f->avatar);
    Gear *g=OPEN_MAP(f,0);
    /* Native origin can be a special spawn outside the main matrix. */
    e->origin=region(g->x>>5,g->z>>5);
    m->args=g;
    m->extra=e;
    m->next=selected;
    /* Both callbacks already run inside StartMenu_WaitApp. */
}

void fly_use(Use *u,Check *d) {
    if(RULES()&CUSTOM) launch(u->task,u->slot);
    else ORIGINAL(u,d);
}

static int from_bag(Task *t) {
    Menu *m=t->work;
    View *v=m->args;
    int fly=v->action==FLY_RESULT && v->item==421;
    FREE(v);
    if(fly) launch(t,BAG_SLOT);
    else resume(t,BAG_SLOT);
    return 0;
}

static Menu *owner(View *v) {
    if(v->mode || v->item!=421 || v->pocket>=8 || v->pockets[v->pocket].id!=3 ||
       !v->check || !v->check->field) return 0;
    Field *f=v->check->field;
    Task *t=f->task;
    Menu *m=t?t->work:0;
    if(!m || v->check!=&m->item || m->args!=v || m->next!=BAG_RETURN ||
       m->state!=WAIT_APP || v->save!=f->save || !allowed(f,m->check.map)) return 0;
    return m;
}

static int press(App *app) {
    Menu *m=owner(app->view);
    if(!m) return CLOSE_MENU;
    /* Give only closes the windows and requests fade-out. Override its result
     * before StartMenu receives it. No item/party operation is performed. */
    int result=GIVE(app);
    app->view->action=FLY_RESULT;
    m->next=from_bag;
    return result;
}

void fly_draw(App *app,u8 *list) {
    const void *old=app->label[MOVE];
    if(!list[0] && list[3]==255 && !app->action[3] && owner(app->view)) {
        app->label[MOVE]=LABEL;
        app->action[3]=press;
        list[3]=MOVE;
    }
    DRAW(app,list);
    app->label[MOVE]=old; /* Bag owns the original String. */
}
