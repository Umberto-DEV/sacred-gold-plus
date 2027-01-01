/* Overlay 12 hooks for initialization, level-up and the four copy-back calls.
 * BattleSetup owns pre-battle slots until the corresponding Party_Copy.
 * Never point a write into the save, the source party or a box. */
typedef unsigned U;
#ifndef UNIT
typedef struct {U cap,n;} Party;
typedef struct {U pad[11],type,skip[14]; Party *teams[4];} Engine;
typedef struct {U type;Party *teams[4];} Start;
typedef void Mon;
#define ENTRY __attribute__((used,noinline))
#define FN(a,t) ((t)((a)|1u))
#define bits FN(0x023ca600,U(*)(void))()
#define init FN(0x02238a68,void(*)(Engine*,Start*))
#define copy FN(0x020748b8,void(*)(Party*,Party*))
#define calc FN(0x0206e27c,void(*)(Mon*))
#define mon FN(0x02074644,Mon*(*)(Party*,int))
#define active (*(Engine *volatile *)0x023dd27cu)
#define recording(e) (((U *)(e))[0x240c/4]&16)
#ifndef AUX
static ENTRY U get(Mon *m, int key){return FN(0x023d126c,U(*)(Mon*,int,void*))(m,key,0);}
static ENTRY void put(Mon *m,int key,U val){FN(0x0206ec40,void(*)(Mon*,int,const void*))(m,key,&val);}
#else
#define get FN(GET_ADDR,U(*)(Mon*,int))
#define put FN(PUT_ADDR,void(*)(Mon*,int,U))
#define restore FN(REST_ADDR,void(*)(Mon*,Mon*,U,U))
#endif
_Static_assert(__builtin_offsetof(Engine,teams)==0x68,"battle team");
#else
#define ENTRY
static Engine *active;
#define recording(e) ((e)->record&16)
#endif

/* The view is scratch in ARM9. It is not part of a save or a Pokemon. */
typedef struct {Start *source; struct {unsigned short hp,cap;} slot[24];} Anchors;
#ifndef UNIT
#define view (*(Anchors *)0x023cb068u)
_Static_assert(sizeof(Anchors)==100,"anchors");
#else
static Anchors view;
#endif

#ifndef AUX
/* Floor with non-zero endpoints fixed. Divisor is a positive HP span. */
static U divhp(U n,U d){
    U r=0;
    for(U b=1u<<15;b;b>>=1) if((d*b)<=n){n-=d*b;r+=b;}
    return r;
}
static U scale(U hp,U a,U b){
    return hp && a>1 ? 1 + divhp((hp-1)*(b-1),a-1) : hp;
}
static U back(U hp,U virt,U real) {
    if(!hp || hp==virt)return hp?real:0;
    U k=1+divhp((hp-1)*(real-1)+virt-2,virt-1);
    return k-(scale(k,real,virt)>hp);
}
static void genes(Mon *m,Mon *old){
    put(m,175,old?get(old,175):0x3fffffff);
    for(U f=13;f<=18;f++)put(m,f,old?get(old,f):0);
}

static void project(Mon *m, U idx) {
    U hp=get(m,163),cap=get(m,164);
    view.slot[idx].hp=hp;
    view.slot[idx].cap=cap;
    genes(m,0);
    calc(m);
    put(m,163,scale(hp,cap,get(m,164)));
}

/* At level-up the game already changed the level, but hasn't yet
 * recalculated stats. Return HP to the original units before CalcMonStats.
 * Reproject using the refreshed real anchor for each successive level. */
ENTRY void restore(Mon *m, Mon *old, U idx, U grow) {
    U hp=get(m,163),v=get(m,164);
    U from=view.slot[idx].hp,r=view.slot[idx].cap;
    U realHp=hp==scale(from,r,v) ? from : back(hp,v,r);
    genes(m,old);
    put(m,164,r);
    put(m,163,realHp);
    if(grow||get(m,161)!=get(old,161)||get(m,112)!=get(old,112)){
        calc(m);
        if(grow)project(m,idx);
    }else{
        for(U k=164;k<=169;k++)put(m,k,get(old,k));
    }
}

ENTRY void enter(Engine *e,Start *s){
    active=0;
    init(e,s);
    U t=e->type;
    if(!(bits&128)||recording(e)||
       !(t<2||t==3||t==0x13||t==0x4a||t==0x4b||t==0x801))return;
    /* Check every party before changing even one combatant. */
    for(U i=0;i<4;i++){
        Party *p=e->teams[i],*q=s->teams[i];
        if(!p||!q||p->cap>6||p->n>p->cap||p->n!=q->n)return;
        for(U j=0;j<4;j++)if(p==s->teams[j]||(i!=j&&p==e->teams[j]))return;
        for(U j=0;j<p->n;j++){
            Mon *m=mon(p,j);
            if(get(m,3)||get(m,5)-1>=493)return;
            if(!get(m,76)&&(!get(m,164)||get(m,163)>get(m,164)))return;
        }
    }
    active=e;view.source=s;
    for(U i=0;i<4;i++){
        Party *p=e->teams[i];
        for(U j=0;j<p->n;j++){
            Mon *m=mon(p,j);
            if(get(m,76))continue;
            project(m,i*6+j);
        }
    }
}
#endif

#if defined(AUX) || defined(UNIT)
static int same(Mon *m,Mon *old){
    return get(m,0)==get(old,0)&&get(m,5)==get(old,5)&&get(m,7)==get(old,7);
}
ENTRY void grow_stats(Mon *m){
    Engine *e=active;
    if(e)for(U i=0;i<4;i++){
        Party *p=e->teams[i],*q=view.source->teams[i];
        for(U j=0;j<q->n;j++)if(mon(p,j)==m){
            Mon *old=mon(q,j);
            if(!get(old,76)&&same(m,old)){
                restore(m,old,i*6+j,1);
                return;
            }
        }
    }
    calc(m);
}

/* Only the original slots participate. A newly caught Pokemon is appended.
 * No held item, PP, experience or status is copied from the pre-battle party. */
ENTRY void leave(Party *p,Party *q,Engine *e){
    if(active==e){
        U i=0;
        while(i<4 && e->teams[i]!=p)i++;
        if(i==3)active=0;
        if(i==4||q!=view.source->teams[i]||p->n<q->n||p->n>6)return;
        for(U j=0;j<q->n;j++){
            Mon *m=mon(p,j), *old=mon(q,j);
            if(!same(m,old))return;
            if(!get(old,76))restore(m,old,6*i+j,0);
        }
    }
    copy(p,q);
}
#ifndef UNIT
__attribute__((naked,used)) void depart(void){
    __asm__ volatile("movs r2,r4\n push {r3,lr}\n bl leave\n pop {r3,pc}\n");
}
#endif
#endif
