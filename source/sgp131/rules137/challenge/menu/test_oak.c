/* Replace only the console resources and cont_main dependencies. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned u32;
typedef unsigned char u8;
typedef unsigned short u16;
enum { A=1, B=2, RIGHT=16, LEFT=32, UP=64, DOWN=128, X=1024, Y=2048 };
enum { K_A=A, K_B=B, K_UP=UP, K_DOWN=DOWN, K_LEFT=LEFT, K_RIGHT=RIGHT };
typedef struct { u32 esito, eventi, salvataggi, cursore; u8 val[2]; } SgpUiState;
static SgpUiState ui;
static u32 state, KEYS, HELD, slot[2], SGP_D1_GUARDIA, SGP_D1_LOAD, d1[2];
#define SGP_UI (&ui)
#define ACTIVE ui.esito
#define K_NEW KEYS
#define F_SALTA(e) ((e)&8)
#define SGP_D1_GUARD 0x5a
#define SGP_LOAD_REJECT 3
#define Q_D1_PLUS 0
#define Q_D1_WILD 1
#define opz_scrivi(q,v) (d1[q]=(v))
#define PaletteFadeBegin(...)
#define PaletteFadeFinished() 1
#define PlaySE(n)
static void cont_disegna(void) {}
/* NATIVE */

#define RULE_MENU_ABI_H
#define SOUND()
#define NATIVE(m,s) cont_main(m, (int *)(s))
#define CHECK(expr) do { if (!(expr)) {fprintf(stderr,"%d: %s\n", __LINE__, #expr); exit(1);} } while(0)
enum { ONE=0x02150000, TWO=0x02100000 };
static u32 save=ONE, offset=0xDE4, refused, checks, change;
static u32 *word_at(u32 addr) {
    if (addr==ONE+0x2305c || addr==TWO+0x2305c) return &offset;
    CHECK(addr==ONE+0x10ac || addr==TWO+0x10ac);
    return &slot[addr==TWO+0x10ac];
}
static u32 guard(u32 owner, u32 fresh) {
    CHECK(owner==ONE && fresh==1 && !ui.salvataggi);
    checks++;
    if (change) save=TWO;
    return refused;
}
#define SAVE save
#define WORD(addr) (*word_at(addr))
#define GUARD_EV(s) guard(s,1)
#define D1_GUARD SGP_D1_GUARDIA
#define D1_LOAD SGP_D1_LOAD
#define REDRAW() cont_disegna()
static u32 scratch[5], buffer[35], draws;
static u8 copy[256];
static unsigned long long bright,dim;
static void wipe(void) {
    bright=dim=0;
}
#define EDITOR ((Session *)scratch)
#define WIN ((void *)1)
#define STRING ((void *)buffer)
#define TEXT copy
#define CLEAR(win) wipe()
#define PRESENT()
#define WIDTH(str) ((str)->size*6u)
#define PRINT(win,str,x,y,color) do { \
    CHECK((win)==WIN && (x)+WIDTH(str)<=224 && (y)+16<=160); \
    CHECK((color)==0x1020f || (color)==0x20f0f); draws++; \
    unsigned token=(str)->text[0]-257; CHECK(token<50); \
    if ((color)==0x1020f) bright|=1ull<<token; else dim|=1ull<<token; \
} while(0)
/* CONTROLLER */

static void key(u32 k) {
    KEYS=HELD=k;
    game_rules_main(0,&state);
    KEYS=HELD=0;
    game_rules_main(0,&state);
}
static void open_game(u32 raw) {
    state=0; ui=(SgpUiState){.esito=5,.val={1,1}};
    SGP_D1_GUARDIA=0x5a; SGP_D1_LOAD=1;
    d1[0]=d1[1]=0; slot[0]=slot[1]=raw;
    save=ONE; offset=0xDE4; checks=refused=change=draws=0;
    buffer[0]=64;
    for (unsigned i=0;i<64;i++) {
        ((u16 *)copy)[i]=128+i*2; copy[128+i*2]=i+1;
    }
    key(0);
}
int main(void) {
    open_game(0);
    CHECK(bright&1);
    key(X); key(A);
    CHECK((dim&(1ull<<12)) && (bright&(1ull<<9)));
    CHECK(state!=1 && !ui.salvataggi && !slot[0] && !d1[0] && !d1[1]);
    key(RIGHT); key(DOWN); key(LEFT); key(B); key(A);
    key(RIGHT); key(DOWN); key(RIGHT); key(A);
    key(DOWN); key(A); key(RIGHT); key(B);
    key(A); key(RIGHT); key(A); key(DOWN); key(A);
    CHECK(state!=1 && !ui.salvataggi && !slot[0] && draws);
    key(X); key(A); key(DOWN); key(RIGHT); key(A); key(B);
    key(RIGHT); /* native Difficulty */
    key(A);
    CHECK(state==1 && ui.salvataggi==1 && slot[0]==0x32564761 && !d1[0] && d1[1]);
    CHECK(game_rules_read()==33 && !checks);
    for (u32 data=0;data<256;data++) {
        u32 raw=rules_encode(data);
        open_game(raw);
        CHECK(game_rules_read()==(data&128 ? 159|(data&32) : (data&64)?(data&63):(data&32)));
        key(X); key(A); key(LEFT); key(A); key(B); key(A);
        CHECK(state==1 && ui.salvataggi && slot[0]==raw);
        open_game(raw); key(X); key(A); key(RIGHT); key(A); key(DOWN); key(DOWN); key(A); key(B);
        CHECK(state==1 && !ui.salvataggi && slot[0]==raw && !d1[0] && !d1[1]);
        open_game(raw); key(X); key(DOWN); key(A);
        key((data&32)?LEFT:RIGHT); key(A); key(DOWN); key(A); key(A);
        CHECK(state==1 && slot[0]==rules_encode(data^32));
        RulesPanel p={(u8)data,(u8)data,1,0};
        if (data&128) {
            p.row=0;
            CHECK(!rules_panel_step(&p,DOWN) && !p.row);
            CHECK(!rules_panel_step(&p,RIGHT) && p.draft==data);
            CHECK(rules_panel_step(&p,LEFT)==RULE_REDRAW && p.draft==data-128);
            CHECK(rules_panel_step(&p,B)==RULE_CANCEL && p.draft==data);
            for (p.row=0;p.row<5;p.row++) for (p.starter_open=0;p.starter_open<2;p.starter_open++) {
                if (p.row) CHECK(!rules_panel_step(&p,LEFT) && !rules_panel_step(&p,RIGHT));
                rules_panel_draw(&p,WIN,STRING);
                CHECK((bright&(1ull<<45)) && (bright&(1ull<<48)) && (bright&(1ull<<49)));
                CHECK(((bright|dim)&(1ull<<46)) && ((bright|dim)&(1ull<<47)));
                CHECK(!((bright|dim)&((1ull<<5)|(1ull<<7))));
                CHECK(((bright|dim)&(1ull<<16)) && ((bright|dim)&(1ull<<18)) && ((bright|dim)&(1ull<<19)));
                CHECK((bright|dim)&(1ull<<(p.starter_open?15:14)));
            }
            continue;
        }
        rules_panel_step(&p,RIGHT);
        CHECK(p.draft==((data&64)?(data|2):data));
        rules_panel_draw(&p,WIN,STRING);
        if (data&64) {
            CHECK((bright&(1ull<<25)) && (bright&(1ull<<26)));
            CHECK((bright&(1ull<<14)) && !(bright&(1ull<<15)));
        }
        rules_panel_step(&p,LEFT);
        CHECK(p.draft==((data&64)?(data&~2u):data));
        CHECK(rules_panel_step(&p,B)==3 && p.draft==data);
    }
    /* Independent edit sequences, including inert remembered custom values. */
    for (unsigned from=0;from<128;from++) for (unsigned to=0;to<128;to++) {
        unsigned raw=rules_encode(from);
        open_game(raw);
        key(X); key(A); if (!(from&64)) key(RIGHT); key(DOWN);
        for (u32 count=(to-from)&3;count;count--) key(RIGHT);
        for (u32 flag=4;flag<=16;flag*=2) {
            key(DOWN); key((to&flag)?RIGHT:LEFT);
        }
        if (!(to&64)) {
            key(UP); key(UP); key(UP); key(UP); key(LEFT);
        }
        key(A); key(DOWN); key(A); key((to&32)?RIGHT:LEFT);
        key(A); key(DOWN); key(A);
        CHECK(slot[0]==raw && !ui.salvataggi && !checks);
        key(A);
        CHECK(state==1 && ui.salvataggi==1);
        CHECK(slot[0]==rules_encode(to));
        CHECK(checks==((from&72)!=72 && (to&72)==72));
    }
    for (u32 from=0;from<256;from++) {
        unsigned raw=rules_encode(from), target=(from<128 ? from|192 : from&127);
        open_game(raw); key(X); key(A);
        if (from<64) key(RIGHT);
        key(from<128 ? RIGHT : LEFT);
        key(A);
        CHECK(!!(bright&(1ull<<45))==(from<128));
        key(DOWN); key(DOWN); key(A);
        CHECK(slot[0]==raw && !checks && !ui.salvataggi);
        key(A);
        CHECK(slot[0]==rules_encode(target) && state==1 && ui.salvataggi);
        CHECK(checks==(from<128 && (from&72)!=72));
    }
    open_game(0);
    key(X); key(A); key(RIGHT); key(RIGHT); key(A); key(DOWN); key(DOWN); key(A);
    refused=1; key(A); CHECK(checks==1 && !slot[0] && !ui.salvataggi);
    refused=0; key(A); CHECK(checks==2 && slot[0]==0x335647c0 && game_rules_read()==159);
    for (u32 i=0;i<7;i++) {
        open_game(0);
        key(X); key(A); key(RIGHT); key(DOWN); key(DOWN); key(DOWN);
        key(RIGHT); key(A); key(DOWN); key(DOWN); key(A);
        if (i==0) SGP_D1_GUARDIA=0;
        if (i==1) SGP_D1_LOAD=3;
        if (i==2) save=TWO;
        if (i==3) slot[0]=1;
        if (i==4) offset=0;
        if (i==5) refused=9;
        if (i==6) change=1;
        key(A);
        CHECK(state!=1 && !ui.salvataggi && !d1[0] && !d1[1]);
        CHECK(slot[0]==(i==3) && !slot[1]);
        if (i>=5) CHECK(checks==1);
        SGP_D1_GUARDIA=0x5a; SGP_D1_LOAD=1; save=ONE; slot[0]=0;
        offset=0xDE4; refused=change=0; checks=0;
        key(A);
        CHECK(state==1 && ui.salvataggi==1 && d1[0] && d1[1]);
        CHECK(slot[0]==0x32564748 && checks==1);
    }
    u32 foreign[]={0x32564700,0x31564701,0x32564780,0x325647ff,0x33564700,0x3356477f,0x12340000,0xffffffff};
    for (unsigned i=0;i<sizeof(foreign)/sizeof(foreign[0]);i++) {
        open_game(foreign[i]); key(X);
        CHECK(bright&(1ull<<44));
        slot[0]=0;
        key(A);
        CHECK(!ui.salvataggi && !slot[0] && state!=1);
        slot[0]=foreign[i]; key(A);
        CHECK(state==1 && ui.salvataggi && slot[0]==foreign[i] && !game_rules_read());
    }
    for (unsigned i=0;i<5;i++) CHECK(!scratch[i]);
    open_game(0); state=0; KEYS=HELD=A;
    for (int i=0;i<5;i++) game_rules_main(0,&state);
    CHECK(state!=1 && !ui.salvataggi);
    key(0); key(A|B); key(LEFT|RIGHT); key(X); key(A);
    key(LEFT|RIGHT); key(A|B); key(Y); key(X); key(DOWN);
    key(LEFT); key(A); key(DOWN); key(DOWN); key(A); key(A);
    CHECK(state==1 && d1[0] && d1[1] && !slot[0]);
    open_game(0); state=0; ui.esito=12; draws=0;
    CHECK(game_rules_main(0,&state)==1 && !draws);
    save=0; CHECK(!game_rules_read());
    save=ONE+1; CHECK(!game_rules_read());
    save=ONE; offset=0; CHECK(!game_rules_read());
    u16 out[3]={5,5,5};
    CHECK(rules_text(44,out,2)==2 && out[0]==301 && out[1]==65535 && out[2]==5);
    CHECK(rules_text(49,out,2)==2 && out[0]==306 && out[1]==65535 && !rules_text(50,out,2));
    CHECK(!rules_text(0,out,1) && !rules_text(100,out,3) && !rules_text(0,NULL,1));
    return 0;
}
