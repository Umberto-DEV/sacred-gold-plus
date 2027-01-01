#include <assert.h>
#include <stdio.h>
#include "rules_profile.h"

int main(void) {
    for (unsigned v=0;v<=255;v++) {
        unsigned raw=0x1234, out=0x1234;
        unsigned active=v&128 ? (v&32)|159 : (v&64 ? v&63 : v&32);
        raw=!v ? 0 : v|(v&128 ? 0x33564700 : 0x32564700);
        assert(rules_encode(v)==raw);
        assert(rules_decode(raw,&out) && out==v);
        assert(rules_effective(raw)==active);
        assert(!!rules_custom(v)==(v>=64 && v<128));
        assert(!!rules_ev_off(v)==!!(active&8));
        if (v&128) assert(rules_change(v,0,-1,1)==(v&127));
        for(unsigned row=0;row<7;row++) for(int d=-2;d<=2;d++) for(int open=0;open<=1;open++) {
            unsigned next=rules_change(v,row,d,open), want=v;
            if(d==1 || d==-1) {
                if(!row) {
                    if(d>0)want=v>=64 ? v|128 : v|64;
                    else want=v>=128 ? v-128 : v&~64u;
                } else if (row==5 || (row<5 && v>=64 && v<128)) {
                    if(row==1 && open)want=(v&~3u)|((v+d)&3u);
                    else want=d>0 ? v|(1u<<row) : v&~(1u<<row);
                }
            }
            assert(next==want);
            assert(open || !((next^v)&1));
        }
        unsigned foreign[]={0x32564700,0x32564780|(v&127),0x33564700|(v&127),0x31564700|v,
                            0x32564600|v,0x33564800|v,0x12340000|v,0xffffffff};
        for(unsigned j=0;j<sizeof(foreign)/sizeof(*foreign);j++){
            out=255;
            assert(!rules_decode(foreign[j],&out) && !out && !rules_effective(foreign[j]));
        }
    }
    puts("256 profiles, 17920 edits, 2048 unknowns");
}
