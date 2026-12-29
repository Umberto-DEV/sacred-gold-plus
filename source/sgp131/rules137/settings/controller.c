static unsigned rule_value(unsigned raw) {
    unsigned v;
    rules_decode(raw,&v);
    return v;
}
static unsigned rule_fields(const SettingsState *s) {
    unsigned changed=s->rules.value^rule_value(s->snapshot.rule_word);
    return ((changed&95u)?1u<<16:0) | ((changed&32u)?1u<<17:0);
}
static unsigned rule_position(unsigned row) {
    return row>=14 ? row-3 : row+(row>=11 ? 3 : 0);
}
static unsigned rule_row(unsigned pos) {
    return pos>=11 && pos<=13 ? pos+3 : pos-(pos>=14 ? 3 : 0);
}
/* One volatile session setting, independent of both persisted rule pages.
 * The logical Plus draft grows into the alignment byte before Shiny. Native
 * Plus capture and storage still enumerate exactly the same five fields. */
enum { PACE_ROW=16, PACE_CURSOR=6, PACE_FIELD=1u<<18, PACE_FAST=2 };
_Static_assert(__builtin_offsetof(SettingsDraft,plus.pace)==11 &&
               __builtin_offsetof(SettingsSnapshot,plus.pace)==11 &&
               __builtin_offsetof(SettingsDraft,shiny)==12 &&
               __builtin_offsetof(SettingsSnapshot,shiny)==12, "unchanged draft layout");
