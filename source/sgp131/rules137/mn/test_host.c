#define HM_HOST 1
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
static int errors;
#define TEST(x) do { if (!(x)) { if (!errors) fprintf(stderr, "line %d %s\n", __LINE__, #x); errors++; }} while(0)
static const unsigned species[] = {123,18,131,68,230,214,130,217};
static const unsigned badge[] = {1,4,3,2,6,0,7,15};
#include "field_actions.h"
static Field fake_field;
static int fake_save;
static unsigned bits, badge_mask, disk_mask, failed, allocations, created, freed;
static void *allocate(unsigned heap, unsigned n){
    TEST(heap==11 && n>=48 && n<=320);
    if(failed)return NULL;
    ++allocations;
    return calloc(1,n);
}
static void release(void *p){ TEST(p); ++freed; free(p); }
static void create(void *p,unsigned id,unsigned level,unsigned iv,unsigned preset,
                   unsigned pid,unsigned mode,unsigned ot){
    TEST(p && id && level && level<=100 && iv<32 && preset==1 && mode==1);
    TEST(((pid ^ ot ^ (pid>>16) ^ (ot>>16))&65535u) >= 8);
    memset(p,0x33,236);
    memcpy(p,&id,sizeof id);
    ++created;
}
#define RULES() bits
#define SAVE(f) ((f)==&fake_field ? &fake_save : NULL)
#define BADGE(s,n) ((s)==&fake_save && (badge_mask & 1u<<(n)))
#define DISK(s,n) ((s)==&fake_save && (disk_mask & 1u<<((n)-420u)))
#define ALLOC allocate
#define FREE release
#define CREATE create
#include "check_cases.h"
#include "field_machines.c"
#include "run_cases.h"
int main(void){
    for(unsigned h=0;h<8;h++){
        for(unsigned n=0;n<64;n++){
            bits=n;
            for(unsigned k=0;k<8;k++){
                badge_mask=(k&1)?0xffffu:(0xffffu^(1u<<badge[h]));
                disk_mask=(k&2)?255u:(255u^(1u<<h));
                failed=k&4;
                void *p=hm_actor(&fake_field,h);
                TEST(!!p==((bits&32)&&k==3));
                if(p)TEST(*(unsigned *)p==species[h]);
                hm_release(p);
                TEST(created==freed && created==allocations);
            }
        }
    }
    TEST(!hm_actor(NULL,0) && !hm_actor(&fake_field,8));
    TEST(created==256);
    cases();
    ice_path();
    dispatch_cases();
    return errors != 0;
}
