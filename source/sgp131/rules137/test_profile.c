#include <assert.h>
#include <stdio.h>

int main(void) {
    unsigned stored, seen=0;
    for (unsigned i=0;i<128;i++) {
        unsigned raw=rules_encode(i);
        assert(raw == (i ? 0x32564700u+i : 0));
        assert(rules_decode(raw,&stored) && stored==i);
        unsigned flags=rules_effective(raw);
        assert(flags==(i&32u)+((i&64u)?i%32:0));
        seen|=1u<<(flags%32);
        for(unsigned row=0;row<7;row++) for(int d=-1;d<=1;d+=2) {
            unsigned next=rules_change(i,row,d,1);
            unsigned after=rules_change(i,row,d,0);
            unsigned mask=row==0 ? 64 : row==1 ? 3 : row<6 ? 1u<<row : 0;
            assert(!((i^next)&~mask) && !((i^after)&~mask) && !((i^after)&1));
            if(row>0 && row<5 && !(i&64)) assert(next==i && after==i);
            else if(row==1) {
                assert((next&3)==((i+d)&3));
                assert((after&2)==(d>0?2u:0u));
            } else assert(after==next && (next&mask)==(d>0 ? mask : 0));
            assert(rules_change(i,row,0,1)==i);
        }
        assert(!rules_decode(0x32564780u+i,&stored) && stored==0);
        assert(!rules_decode(0x31564700u+i,&stored) && stored==0);
        assert(rules_effective(0x32564600u+i)==0);
    }
    assert(seen==~0u && !rules_decode(0x32564700,&stored) && !stored);
    assert(!rules_decode(~0u,&stored) && !stored);
    puts("128 profiles, 3584 edits");
}
