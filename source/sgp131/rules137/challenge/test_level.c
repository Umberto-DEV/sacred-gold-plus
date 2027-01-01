/* Synthetic parties. Compare native HP with an independent inverse conversion. */
#include <stdio.h>
#include <assert.h>
#include <string.h>
typedef struct { unsigned f[180]; } Mon;
typedef struct { unsigned cap,n; Mon mons[6]; } Party;
typedef struct { unsigned type,record; Party *teams[4]; } Engine;
typedef struct { Party *teams[4]; } Start;
static unsigned bits, exported;
static void init(Engine *engine,Start *src){
    for(int i=0;i<4;i++) *engine->teams[i]=*src->teams[i];
}
static unsigned get(Mon *m,int field){return m->f[field];}
static void put(Mon *m,int field,unsigned val){m->f[field]=val;}
static Mon *mon(Party *p,int i){assert(i>=0&&(unsigned)i<p->n);return &p->mons[i];}
static void copy(Party *p,Party *q){*q=*p;exported++;}
static unsigned base=45;
static void calc(Mon *m){
    unsigned level=get(m,161), cap=get(m,164), h=get(m,163);
    unsigned after=get(m,5)==292 ? 1 : (2*base+(get(m,175)&31)+get(m,13)/4)*level/100+level+10;
    put(m,164,after);
    if(h || !cap) {
        if(!h)h=after;
        else if(after<cap){if(h>after)h=after;}
        else h+=after-cap;
        put(m,163,h);
    }
}
#define UNIT
#include "battle.c"
static Party src[4], dst[4];
static Engine e;
static Start s;
static U project_ref(U hp, U r, U v) { return !hp || r==1 ? hp : 1+((hp-1)*(v-1))/(r-1); }
static U unproject_ref(U hp, U r, U v, U origin){
    if(hp==project_ref(origin,r,v))return origin;
    if(!hp||hp==v)return hp?r:0;
    /* Inverse independently by monotone binary lookup, first >= hp. */
    U lo=1,hi=r;
    while(lo<hi){U mid=(lo+hi)/2;if(project_ref(mid,r,v)<hp)lo=mid+1;else hi=mid;}
    return project_ref(lo,r,v)>hp?lo-1:lo;
}
static U cap(U l,U iv,U ev){return (2*base+iv+ev/4)*l/100+l+10;}
static void seed(U type,U iv,U ev,U l,U hp){
    bits=159;e.type=type;e.record=0;exported=0;
    for(U i=0;i<4;i++){
        src[i].cap=6;src[i].n=0;s.teams[i]=src+i;e.teams[i]=dst+i;
    }
    Mon *m=&src->mons[0];src->n=1;
    put(m,0,42);put(m,5,11);put(m,7,17);put(m,161,l);put(m,163,hp);put(m,164,cap(l,iv,ev));
    put(m,175,iv);put(m,13,ev);
    enter(&e,&s);assert(active==&e);
}
static void finish(void){
    for(U i=0;i<4;i++)leave(dst+i,src+i,&e);
    assert(exported==4&&!active);
}
static void old_cases(void){
    U n=0;
    for(U k=0;k<3;k++){
        U iv=k?31:0, ev=k==2?252:0;
        for(U l=5;l<100;l++)for(U hp=0;hp<=cap(l,iv,ev);hp++){
            seed(1,iv,ev,l,hp);
            Mon *m=mon(dst,0);put(m,161,l+1);grow_stats(m);
            finish();
            m=mon(src,0);
            assert(get(m,164)==cap(l+1,iv,ev)&&get(m,175)==iv&&get(m,13)==ev);
            assert(get(m,163)==(hp?hp+cap(l+1,iv,ev)-cap(l,iv,ev):0));
            n++;
        }
    }
    printf("Crescita di un livello, base 45. %u corretti\n",n);
}
static void mixed_cases(void){
    U n=0,skip=0,fall=0;
    const U bases[]={20,35,45,65,90,120,255};
    for(U b=0;b<sizeof(bases)/sizeof(*bases);b++){
        base=bases[b];
        for(U prof=0;prof<5;prof++){
            const U ivs[]={0,7,31,31,0},evs[]={0,8,0,252,252};
            U iv=ivs[prof],ev=evs[prof];
            for(U l=5;l<=97;l+=4){
                U r=cap(l,iv,ev),v=cap(l,31,0),origin=r-1;
                for(U h=0;h<=v;h++){
                    seed(3,iv,ev,l,origin);
                    Mon *m=mon(dst,0);
                    U actual=origin;
                    for(U k=0;k<3;k++){
                        U cr=cap(l+k,iv,ev),cv=cap(l+k,31,0);
                        U x=k==0?h:k==1?(h+7<=cv?h+7:cv):(h*3)%(cv+1);
                        put(m,163,x);
                        U next=unproject_ref(x,cr,cv,actual);
                        U nr=cap(l+k+1,iv,ev),nv=cap(l+k+1,31,0);
                        actual=next?next+nr-cr:0;
                        put(m,161,l+k+1);grow_stats(m);
                        U y=get(m,163);
                        assert(get(m,164)==nv && y==project_ref(actual,nr,nv));
                        assert(get(m,175)==0x3fffffff && get(m,13)==0);
                        if(x&&y<x){
                            if(!fall)printf("Primo calo durante livello. base %u IV %u EV %u lv %u reale %u/%u virtuale %u/%u -> %u/%u -> reale %u/%u\n",base,iv,ev,l+k,next,cr,x,cv,y,nv,actual,nr);
                            fall++;
                        }
                        if(x&&y==x)skip++;
                        n++;
                    }
                    finish();
                    assert(get(mon(src,0),163)==actual && get(mon(src,0),164)==cap(l+3,iv,ev));
                    assert(get(mon(src,0),175)==iv && get(mon(src,0),13)==ev);
                }
            }
        }
    }
    printf("Livelli misti %u. Riscontri invariati in lotta %u, cali %u\n",n,skip,fall);
}
static void parties(void){
    const U allowed[]={0,1,3,0x13,0x4a,0x4b,0x801};
    base=45;
    for(U t=0;t<sizeof(allowed)/sizeof(*allowed);t++){
        Party before[4],expected[4];
        memset(src,0,sizeof(src));
        bits=159;e.type=allowed[t];e.record=0;exported=0;
        for(U i=0;i<4;i++){
            s.teams[i]=src+i;e.teams[i]=dst+i;
            src[i].cap=6;src[i].n=6;
            for(U j=0;j<6;j++){
                Mon *m=mon(src+i,j);U slot=6*i+j;
                put(m,0,42);put(m,7,90);put(m,5,j==4?292:11);
                put(m,76,j==3);
                put(m,175,slot);put(m,161,10+slot);
                for(U k=13;k<=18;k++)put(m,k,slot+k);
                calc(m);
                if(j==1)put(m,163,0);
                if(j!=4&&j!=1)put(m,163,2+slot);
            }
        }
        memcpy(before,src,sizeof(before));
        memcpy(expected,src,sizeof(expected));
        enter(&e,&s);assert(active==&e);
        for(U round=0;round<3;round++){
            for(U a=0;a<24;a++){
                U slot=(37*a+5*round)%24,i=slot/6,j=slot%6;
                Mon *m=mon(dst+i,j),*r=mon(expected+i,j);
                if(j==3){assert(!memcmp(m,r,sizeof(*m)));continue;}
                assert(get(m,175)==0x3fffffff);
                for(U k=13;k<=18;k++)assert(!get(m,k));
                U hp=get(r,163),real=get(r,164),v=get(m,164),x=get(m,163);
                assert(x==project_ref(hp,real,v));
                if(j==1&&round==0){assert(!hp&&!x);continue;}
                switch(j){
                    case 0:x=round==1?v:x-1;break;
                    case 1:x=round==1?v/2:v;break;
                    case 2:x=1;break;
                    case 4:assert(x==1);break;
                    case 5:x=round==1?1:v;break;
                }
                put(m,163,x);
                put(r,163,unproject_ref(x,real,v,hp));
                put(r,161,get(r,161)+1);put(m,161,get(r,161));
                put(m,8,100+round);put(r,8,100+round);
                put(m,6,3+round);put(r,6,3+round);
                put(m,58,8+round);put(r,58,8+round);
                put(m,160,1);put(r,160,1);
                calc(r);grow_stats(m);
                assert(get(m,164)==(j==4?1:cap(get(r,161),31,0)));
                assert(get(m,163)==project_ref(get(r,163),get(r,164),get(m,164)));
            }
        }
        assert(!memcmp(src,before,sizeof(src)));
        finish();
        assert(!memcmp(src,expected,sizeof(src)));
    }
    puts("7 tipi attivi per 24 posti e 3 tornate, PID e AO ripetuti. Parità integrale.");
}
/* Re-entering the engine must also clear the old projection when the
 * new battle is out of scope. Use a valid party with deliberately low IVs. */
static void exclusions(void) {
    static const unsigned special[] = {2, 4, 0x11, 0x20, 0x80, 0x101, 0x400, 0x1000, ~0u};
    base = 45;
    memset(src, 0, sizeof(src));
    seed(1, 4, 12, 24, 21);
    for (U i = 0; i < sizeof(special)/sizeof(*special); i++) {
        e.type = special[i];
        enter(&e, &s);
        assert(!active && !memcmp(dst, src, sizeof(src)));
    }
    e.type = 1;
    for (bits = 0; bits < 128; bits++) {
        enter(&e, &s);
        assert(!active && !memcmp(dst, src, sizeof(src)));
    }
    bits = 159;
    e.record = 16;
    enter(&e, &s);
    assert(!active && !memcmp(dst, src, sizeof(src)));
    e.record = 0;
    /* A bad final slot must not leave the first three parties projected. */
    src[3] = src[0];
    static const U fields[][2] = {{3, 1}, {5, 0}, {5, 494}, {164, 0}, {163, 999}};
    for (U i = 0; i < sizeof(fields)/sizeof(*fields); i++) {
        put(mon(src+3, 0), fields[i][0], fields[i][1]);
        enter(&e, &s);
        assert(!active && !memcmp(dst, src, sizeof(src)));
        src[3] = src[0];
    }
}

static void capture_and_ownership(void) {
    /* A catch appended to the party has no pre-battle slot to restore. */
    seed(0, 4, 12, 24, 21);
    Mon caught = *mon(dst, 0);
    put(&caught, 0, 9);
    put(&caught, 5, 75);
    dst[0].mons[1] = caught;
    dst[0].n = 2;
    put(mon(dst, 0), 54, 7);
    finish();
    assert(src[0].n == 2 && !memcmp(mon(src, 1), &caught, sizeof(caught)));
    assert(get(mon(src, 0), 175) == 4 && get(mon(src, 0), 13) == 12);
    assert(get(mon(src, 0), 54) == 7);
    /* A foreign slot must never receive this party's saved IVs or EVs. */
    static const U identity[] = {0, 5, 7};
    for (U i = 0; i < sizeof(identity)/sizeof(*identity); i++) {
        seed(1, 7, 8, 24, 13);
        Party before = src[0];
        put(mon(dst, 0), identity[i], 99);
        for (U j = 0; j < 4; j++) leave(dst+j, src+j, &e);
        assert(!active && exported == 3 && !memcmp(&before, src, sizeof(before)));
    }
}

/* A change of lead selects a slot, without physically sorting the party.
 * Append a capture while the original slots hold temporary stats. Then
 * enter a new Default battle to check what really persisted. */
static void switch_and_capture(void) {
    for (U count = 1; count < 6; count++) {
        for (U lead = 0; lead < count; lead++) {
            memset(src, 0, sizeof(src));
            bits = 159;
            e.type = 0;
            e.record = 0;
            exported = 0;
            for (U i = 0; i < 4; i++) {
                s.teams[i] = &src[i];
                e.teams[i] = &dst[i];
                src[i].cap = 6;
            }
            src[0].n = count;
            for (U i = 0; i < count; i++) {
                Mon *m = mon(src, i);
                put(m, 0, 100+i);
                put(m, 5, 9+i);
                put(m, 7, 42);
                put(m, 161, 40);
                put(m, 175, i+1);
                for (U k = 13; k <= 18; k++) put(m, k, k+i);
                put(m, 58, 12);
                calc(m);
            }
            Party expected = src[0];
            enter(&e, &s);
            assert(active == &e);
            for (U i = 0; i < count; i++) {
                Mon *m = mon(dst, i);
                assert(get(m, 175) == 0x3fffffff);
                for (U k = 13; k <= 18; k++) assert(!get(m, k));
            }
            /* The selected mon loses one PP. The replaced lead fainted. */
            put(mon(dst, lead), 58, 11);
            put(mon(&expected, lead), 58, 11);
            if (lead) {
                put(mon(dst, 0), 163, 0);
                put(mon(&expected, 0), 163, 0);
            }
            Mon caught = {0};
            put(&caught, 0, 1234);
            put(&caught, 5, 75);
            put(&caught, 7, 42);
            put(&caught, 161, 47);
            put(&caught, 175, 0x3fffffff);
            calc(&caught);
            dst[0].mons[count] = expected.mons[count] = caught;
            dst[0].n = expected.n = count+1;
            finish();
            assert(!memcmp(src, &expected, sizeof(expected)));
            bits = 0;
            exported = 0;
            enter(&e, &s);
            assert(!active && !memcmp(dst, &expected, sizeof(expected)));
            finish();
            assert(!memcmp(src, &expected, sizeof(expected)));
        }
    }
}

int main(void) {
    old_cases();
    mixed_cases();
    parties();
    exclusions();
    capture_and_ownership();
    switch_and_capture();
    return 0;
}
