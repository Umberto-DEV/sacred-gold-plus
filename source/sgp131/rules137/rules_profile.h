#ifndef SGP_RULES_PROFILE_H
#define SGP_RULES_PROFILE_H
enum { RULES_V2=0x32564700, RULES_MACHINES=32, RULES_CUSTOM=64 };

static inline int rules_decode(unsigned raw, unsigned *stored) {
    int valid=!raw || raw-RULES_V2-1u < 127u;
    *stored=valid ? raw & 127u : 0;
    return valid;
}
static inline unsigned rules_encode(unsigned stored) {
    return stored ? RULES_V2 | stored : 0;
}
static inline unsigned rules_effective(unsigned raw) {
    if ((raw & ~127u) != RULES_V2) return 0;
    return raw & ((raw & RULES_CUSTOM) ? 63u : RULES_MACHINES);
}
static inline unsigned rules_change(unsigned value,unsigned row,int direction,int starter_open) {
    if (row>5 || (direction!=1 && direction!=-1)) return value;
    if (row && row<5 && !(value&RULES_CUSTOM)) return value;
    if (row==1 && starter_open) return (value&~3u) | ((value+direction)&3u);
    unsigned bit=row ? 1u<<row : RULES_CUSTOM;
    return direction>0 ? value|bit : value&~bit;
}
#endif
