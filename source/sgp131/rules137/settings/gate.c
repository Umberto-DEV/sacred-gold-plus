static unsigned rule_gate(const SettingsState *s,unsigned raw,unsigned open,unsigned save) {
    unsigned before,after=s->rules.value;
    if(!rule_fields(s))return 0;
    if(raw!=s->snapshot.rule_word || !rules_decode(raw,&before) || after>127 ||
       s->rules.page || (((before^after)&1) && (!open || !s->snapshot.starter_open)))return 4;
    if((after&72)==72 && !(rules_effective(raw)&8))return RULE_EV(save);
    return 0;
}
