#include <assert.h>
#include <string.h>
int main(void) {
    for (unsigned v=0; v<=31; ++v) {
        unsigned a[7],b[7];
        memset(a,0x33,sizeof(a));
        memset(b,0x33,sizeof(b));
        assert(original(v,a)==decoded(v,b));
        assert(!memcmp(a,b,sizeof(a)));
    }
    return 0;
}
