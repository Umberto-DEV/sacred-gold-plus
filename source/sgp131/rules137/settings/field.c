static int rule_options(unsigned f){
    unsigned task=WORD(f+16),process=WORD(f),menu,manager;
    if(!oidrange(task,32) || WORD(task+24)!=f || !oidrange(process,16) || WORD(process))return 0;
    menu=WORD(task+12);
    manager=WORD(process+4);
    return oidrange(menu,0x388) && HALF(menu+0x26)==5 && oidrange(manager,40) &&
           WORD(manager+24) && WORD(manager+24)==WORD(menu+0x380);
}
