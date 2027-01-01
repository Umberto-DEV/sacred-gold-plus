/* Included between the existing ABSENT test and the two overlay 36
 * callbacks. Never access a FieldSystem here. There is none before entry. */
#include "../challenge/rules_profile.h"

/* Overlay 36 has initialized the new save before entering this sheet.
 * The existing exit releases heap 75 and hands the same SaveData on to
 * the original Oak application, even on B or a skipped sheet. */
#undef SGP_TPL_NUOVA_SUCC
#define SGP_TPL_NUOVA_SUCC 0x02106068u

#define WORD(a) (*(volatile u32 *)(a))
#define HALF(a) (*(volatile u16 *)(a))
#define BYTE(a) (*(volatile u8 *)(a))
#define SAVE WORD(0x021D2228u)
#define HELD WORD(0x021D1150u)
#define REPEATED WORD(0x021D1158u)
#define GET_OPTIONS FN(void *(*)(void *),0x02028EA8u)
#define EV_GUARD FN(u32 (*)(const void *,u32),0x023C8E20u)
#define DRAFT ((Avvio *)0x023D9FACu)

typedef struct {
    u8 row, top, count, pending, val[16], valid[16];
    u8 starter, new_game, painted_frame, gate;
    u32 save, options, raw;
    u16 native, color;
    u8 rules, original, plus, wild, anim, wifi, mirror_plus, mirror_wild;
    u8 help, delay;
    u16 lower_epoch;
} Avvio;

_Static_assert(SGP_UI_STATO_ADDR + sizeof(SgpUiState)==0x023D9FACu,"window");
_Static_assert(0x023D9FACu + sizeof(Avvio)<=0x023D9FF0u,"guard");
_Static_assert(0x023D9FACu + __builtin_offsetof(Avvio,lower_epoch)==0x023D9FEEu,"lower epoch");
enum { PROFILE=2, TM=7, FRAME, COLOR, ANIM, WIFI };

static unsigned avvio_id(const Avvio *s,unsigned ordinal) {
    return s->count==8 && ordinal>PROFILE ? ordinal+4 : ordinal;
}

#define KEY_INFO 0x800u
#define PRESENT FN(u32 (*)(u32,u32),0x023CA800u)
#define FIRST_LOWER() PRESENT(0,0)
#include "first_draw.inc"

static void redraw(Avvio *s) {
    avvio_draw(s);
    CopyWindowToVram(SGP_CONT_FIN);
}

static void sync_rules(Avvio *s) {
    unsigned v=s->rules;
    s->val[PROFILE]=(v&RULES_CHALLENGE)?2:!!(v&RULES_CUSTOM);
    s->count=rules_custom(v)?12:8;
    s->val[3]=v&(s->starter?3u:2u);
    for(unsigned id=4;id<=TM;id++)s->val[id]=(v>>(id-2))&1;
}

static unsigned starter_open(const Avvio *s) {
    return s->new_game || (!HALF(s->save+0xe54) && !(BYTE(s->save+0x10e1)&4));
}

static int located(u32 p) {
    return !(p&3) && p-0x02000000u<=0x003c0000u-0x2330cu && WORD(p+0x2305c)==0xde4;
}

/* The initial Plus proposal still has the two independent switches set.
 * All other rows are snapshots. Never normalize a foreign owner on A. */
static void cont_disegna(void) {
    Avvio *s=DRAFT;
    for(unsigned i=0;i<sizeof(*s);i++)((volatile u8 *)s)[i]=0;
    s->new_game=F_MODO(SGP_UI->esito);
    s->gate=1;
    s->save=SAVE;
    s->plus=SGP_CHUNK[C_PLUS];
    s->wild=SGP_CHUNK[C_SELVATICI];
    s->mirror_plus=SGP_D1_ACTIVE_PLUS;
    s->mirror_wild=SGP_D1_ACTIVE_WILD;
    s->val[0]=s->val[1]=1;
    s->valid[0]=s->plus<=1;
    s->valid[1]=s->wild<=1;
    s->anim=SGP_CHUNK[C_ANIM];
    s->wifi=SGP_CHUNK[C_WIFI];
    s->valid[ANIM]=SGP_ANIM_GUARD==0x5a && s->anim<=1;
    s->valid[WIFI]=SGP_W1_MAGIC==SGP_W1_MAGIC_OK && s->wifi<=3;
    s->val[ANIM]=s->anim==1;
    s->val[WIFI]=s->wifi>=2 && s->wifi<=3 ? s->wifi-1 : 0;
    if(located(s->save)){
        s->starter=starter_open(s);
        s->raw=WORD(s->save+0x10ac);
        unsigned value;
        unsigned valid=rules_decode(s->raw,&value);
        for(unsigned id=PROFILE;id<=TM;id++)s->valid[id]=valid;
        s->rules=s->original=value;
        u32 offset=WORD(s->save+0x2302c);
        if(!(offset&3) && offset<0xde4 && (u32)GET_OPTIONS((void *)s->save)==s->save+16+offset){
            s->options=s->save+16+offset;
            s->native=HALF(s->options);
            s->color=HALF(s->options+2);
            unsigned frame=(s->native>>10)&31;
            unsigned color=s->color?s->color-0xc960u:0;
            if(frame<20){s->valid[FRAME]=1;s->val[FRAME]=frame;}
            if(!s->color || color-1<4){s->valid[COLOR]=1;s->val[COLOR]=color;}
        }
    }
    sync_rules(s);
    redraw(s);
}

static unsigned commit_first(const Avvio *s) {
    u32 p=s->save;
    if(SAVE!=p || !located(p))return 4;
    if(s->valid[PROFILE] && rules_ev_off(s->rules) && !rules_ev_off(s->original)){
        unsigned reason=EV_GUARD((const void *)p,s->new_game);
        if(reason)return reason<=3?reason:3;
    }
    /* No further native call before the last store. This page is the sole
     * main-thread editor and does not perform any flash operation. */
    if(SAVE!=p || !located(p) || K_NEW!=K_A || SGP_UI->esito!=1u+4u*s->new_game ||
       !cont_deve_chiedere() || starter_open(s)!=s->starter || WORD(p+0x10ac)!=s->raw ||
       SGP_CHUNK[C_PLUS]!=s->plus || SGP_CHUNK[C_SELVATICI]!=s->wild ||
       SGP_D1_ACTIVE_PLUS!=s->mirror_plus || SGP_D1_ACTIVE_WILD!=s->mirror_wild ||
       (s->valid[ANIM] && (SGP_ANIM_GUARD!=0x5a || SGP_CHUNK[C_ANIM]!=s->anim)) ||
       (s->valid[WIFI] && (SGP_W1_MAGIC!=SGP_W1_MAGIC_OK || SGP_CHUNK[C_WIFI]!=s->wifi)) ||
       (s->options && (WORD(p+0x2302c)!=s->options-p-16 || HALF(s->options)!=s->native ||
                        HALF(s->options+2)!=s->color)))return 4;
    if(s->valid[PROFILE] && s->rules!=s->original)WORD(p+0x10ac)=rules_encode(s->rules);
    if(s->valid[0])SGP_D1_ACTIVE_PLUS=SGP_CHUNK[C_PLUS]=s->val[0];
    if(s->valid[1])SGP_D1_ACTIVE_WILD=SGP_CHUNK[C_SELVATICI]=s->val[1];
    if(s->valid[FRAME])HALF(s->options)=(s->native&~0x7c00u)|(s->val[FRAME]<<10);
    if(s->valid[COLOR])HALF(s->options+2)=s->val[COLOR]?0xc960+s->val[COLOR]:0;
    if(s->valid[ANIM])SGP_CHUNK[C_ANIM]=s->val[ANIM];
    if(s->valid[WIFI] && s->val[WIFI]!=(s->wifi>=2?s->wifi-1:0))
        SGP_CHUNK[C_WIFI]=s->val[WIFI]?s->val[WIFI]+1:0;
    return 0;
}

static unsigned cycle(unsigned old,unsigned limit,int direction) {
    if(direction<0)return old?old-1:limit-1;
    return old+1==limit?0:old+1;
}

static u32 cont_main(void *manager,int *state) {
    (void)manager;
    SgpUiState *u=SGP_UI;
    Avvio *s=DRAFT;
    if(F_SALTA(u->esito))return 1;
    if(*state==2){
        if(--s->delay && !(K_NEW&(K_A|K_B)))return 0;
        goto leave;
    }
    if(*state==1){
        if(!PaletteFadeFinished())return 0;
        s->lower_epoch=0;
        ToggleBgLayer(2,0);
        ToggleBgLayer(5,0);
        ToggleBgLayer(4,0);
        return 1;
    }
    if(s->gate){s->gate=!!(HELD&0xf03);return 0;}
    unsigned key=K_NEW;
    if(s->help || key==KEY_INFO){
        if(key==KEY_INFO || key==K_A || key==K_B){
            unsigned show=!s->help;
            s->help=PRESENT(show?s->row+2:14,s->val[FRAME]) && show;
            PlaySE(show?SE_SCORRI:SE_ANNULLA);
        }
        return 0;
    }
    /* Reuse the native repeat delay for scrolling and frame previews only.
     * A held button cannot re-confirm a rejected transaction. */
    if(!key){
        key=REPEATED;
        if(key!=HELD || !(key&(s->row==FRAME?0xf0:0xc0)))return 0;
    }
    if(!key || key&(key-1) || !(key&0xf3))return 0;
    unsigned row=s->row;
    s->pending=0;
    u->eventi++;
    if(key==K_A || key==K_B){
        if(key==K_A){
            s->pending=commit_first(s);
            if(s->pending){redraw(s);return 0;}
            u->salvataggi++;
        }
        PlaySE(key==K_A?SE_SALVA:SE_ANNULLA);
        u->esito=(u->esito&~3u)|2u;
        if(key==K_A && s->new_game && PRESENT(1,s->val[FRAME])){
            s->delay=90; /* This overlay advances every other VBlank. */
            *state=2;
            return 0;
        }
leave:
        PaletteFadeBegin(0u,0u,0u,0u,6u,1u,HEAP_NOSTRO);
        *state=1;
        return 0;
    }
    int direction=(key&(K_LEFT|K_UP))?-1:1;
    if(key&(K_UP|K_DOWN)){
        unsigned n=row-(s->count==8 && row>=TM?4:0);
        n=cycle(n,s->count,direction);
        s->row=avvio_id(s,n);
        if(n<s->top)s->top=n;
        if(n>=s->top+5u)s->top=n-4;
    }else if(!s->valid[row]){
        s->pending=3;
    }else if(row>=PROFILE && row<=TM){
        s->rules=rules_change(s->rules,row-PROFILE,direction,s->starter);
        sync_rules(s);
    }else{
        unsigned limit=row==FRAME?20:row==COLOR?5:row==WIFI?3:2;
        s->val[row]=cycle(s->val[row],limit,direction);
    }
    PlaySE(SE_SCORRI);
    redraw(s);
    return 0;
}
