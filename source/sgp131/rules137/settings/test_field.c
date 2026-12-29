#include <assert.h>
static unsigned ram[2048];
#define WORD(x) ram[(x)/4]
#define HALF(x) ((unsigned short)(WORD(x)>>16))
static int oidrange(unsigned p,unsigned n){return p && !(p&3) && p<=sizeof(ram)-n;}
#include "field.c"
int main(void){
    unsigned f=16,task=64,process=96,menu=128,manager=1280;
    assert(!rule_options(f));
    WORD(f)=process;WORD(f+16)=task;WORD(task+24)=f;
    WORD(task+12)=menu;WORD(process+4)=manager;
    WORD(menu+0x24)=5u<<16;
    assert(!rule_options(f));
    WORD(manager+24)=WORD(menu+0x380)=1500;
    assert(rule_options(f));
    WORD(f+16)=1024;assert(!rule_options(f));WORD(f+16)=task;
    WORD(menu+0x24)=12u<<16;assert(!rule_options(f));
    WORD(menu+0x24)=5u<<16;WORD(manager+24)=1504;assert(!rule_options(f));
    WORD(manager+24)=1500;WORD(process)=1;assert(!rule_options(f));
}
