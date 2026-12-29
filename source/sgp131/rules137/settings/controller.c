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
    return row>=14 ? row-3 : row+(row>=11 ? 2 : 0);
}
static unsigned rule_row(unsigned pos) {
    return pos==11 || pos==12 ? pos+3 : pos-(pos>=13 ? 2 : 0);
}
