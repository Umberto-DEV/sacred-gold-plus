#ifndef FLY_ABI_H
#define FLY_ABI_H
#include "../mn/field_actions.h"

typedef int (*Callback)(Task *);
typedef struct { Task *task; u16 slot, index; } Use;
typedef struct { u32 map, state, flags, tile; void *avatar; Field *field; } ItemCheck;
typedef struct {
    u8 prefix[0x26];
    u16 state;
    u8 icons[0x354-0x28];
    Callback next;
    ItemCheck item;
    Check check;
    void *args, *extra;
} Menu;

typedef struct { void *slots; u32 pos; u8 id, count; u16 pad; } Pocket;
typedef struct {
    void *save;
    Pocket pockets[8];
    u8 pocket, mode;
    u16 item, action, pad;
    void *cursor;
    ItemCheck *check;
} View;
typedef struct App {
    u8 ui[0x234];
    View *view;
    u8 resources[0x300-0x238];
    const void *label[16];
    u8 items[0x7f0-0x340];
    int (*action[5])(struct App *);
} App;
typedef struct {
    u32 options[2], x, z;
    u16 map, header;
    u32 yes, col, row;
    u16 destination, matrix;
    void *save;
} Gear;
typedef struct { u16 map; u8 flag, x, y, extent; } Point;
typedef struct {
    /* Native FlyTaskEnv prefix. The party branch is never executed. */
    Field *field;
    u16 state, follower, destination, x, y, slot;
    void *mon, *effect, *movement;
    u8 posture, point, origin;
    void *save;
    u32 map, start_x, start_z;
} Flight;

#ifndef HM_HOST
#define AT(t,m,n) _Static_assert(__builtin_offsetof(t,m)==(n),#t "." #m)
AT(Menu,state,0x26); AT(Menu,next,0x354); AT(Menu,check,0x370); AT(Menu,args,0x380);
AT(View,item,0x66); AT(View,action,0x68); AT(View,check,0x70);
AT(App,view,0x234); AT(App,label,0x300); AT(App,action,0x7f0);
AT(Gear,yes,0x14); AT(Gear,destination,0x20); AT(Gear,save,0x24);
AT(Flight,mon,0x10); AT(Flight,movement,0x18); AT(Flight,posture,0x1c);
_Static_assert(sizeof(Point)==6,"compact flypoint");
#endif
#endif
