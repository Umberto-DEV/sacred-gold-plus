#ifndef SGP_RULES_PROFILE_H
#define SGP_RULES_PROFILE_H

/* Zero and the 127 canonical V2 profiles retain their original encoding.
 * Only V3 with bit 7 set enables Challenge. The low seven bits are the
 * previous settings, including the independent TM/HM choice. */
enum { RULES_V2=0x32564700, RULES_V3=0x33564700,
       RULES_MACHINES=32, RULES_CUSTOM=64, RULES_CHALLENGE=128 };

static inline int rules_decode(unsigned raw, unsigned *stored) {
    int valid=!raw || raw-RULES_V2-1u < 127u || (raw&~127u)==(RULES_V3|RULES_CHALLENGE);
    *stored=valid ? raw & 255u : 0;
    return valid;
}
static inline unsigned rules_encode(unsigned stored) {
    return stored ? (stored&RULES_CHALLENGE ? RULES_V3 : RULES_V2) | stored : 0;
}
static inline int rules_custom(unsigned value) {
    return (value&(RULES_CUSTOM|RULES_CHALLENGE))==RULES_CUSTOM;
}
static inline int rules_ev_off(unsigned value) {
    return (value&RULES_CHALLENGE) || (value&72u)==72u;
}
static inline unsigned rules_effective(unsigned raw) {
    if ((raw&~127u)==(RULES_V3|RULES_CHALLENGE))
        return RULES_CHALLENGE | 31u | (raw&RULES_MACHINES);
    if ((raw&~127u)!=RULES_V2) return 0;
    return raw & ((raw&RULES_CUSTOM) ? 63u : RULES_MACHINES);
}
static inline unsigned rules_change(unsigned value,unsigned row,int direction,int starter_open) {
    if (row>5 || (direction!=1 && direction!=-1)) return value;
    if (!row) {
        if (value&RULES_CHALLENGE) return direction<0 ? value&127u : value;
        if (direction<0) return value&~RULES_CUSTOM;
        return value | (value&RULES_CUSTOM ? RULES_CHALLENGE : RULES_CUSTOM);
    }
    if (row<5 && !rules_custom(value)) return value;
    if (row==1 && starter_open) return (value&~3u) | ((value+direction)&3u);
    unsigned bit=1u<<row;
    return direction>0 ? value|bit : value&~bit;
}
#endif
