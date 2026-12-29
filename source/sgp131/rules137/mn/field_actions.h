#ifndef FIELD_ACTIONS_H
#define FIELD_ACTIONS_H
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
/* Prefixes of field objects. The host checks use the same named fields. */
typedef struct Field {
    void *process, *map_system, *background, *save;
    struct Task *task;
    void *events;
    u32 bottom, saved;
    u32 *location;
    void *unused[7];
    void *avatar;
    u32 objects[11];
    u32 load_type;
} Field;
typedef struct Task {
    struct Task *parent;
    int (*run)(struct Task *);
    u32 state;
    void *work, *extra, *owned;
    Field *field;
} Task;
typedef struct Msg {
    u16 type, heap, archive, file;
    const void *data;
} Msg;
typedef struct Ctx Ctx;
typedef int (*Command)(Ctx *);
struct Ctx {
    u8 depth, mode, comparison, id;
    Command native;
    const u8 *pc, *stack[20];
    const Command *table;
    u32 count;
    __UINTPTR_TYPE__ data[4];
    Task *manager;
    Msg *msg;
    const u8 *base;
    Field *field;
};
typedef struct Check {
    u32 map;
    Field *field;
    void *object;
    u16 flags;
} Check;
typedef struct Anim {
    u32 show, gender;
    void *mon, *banner;
} Anim;
typedef struct Route {
    u16 start, stop, resume;
    u8 hm, result;
} Route;
typedef struct Request {
    const Route *route;
    void *map_system, *avatar, *object, *save;
    u32 map, state, dir, x, z;
    Command wait;
    void *mon, *banner;
    u16 target_id;
    u8 phase, rejected, busy;
} Request;
struct Binding {
    Route entry[14];
    u32 (*check[8])(Check *);
    Command message;
    void (*init)(Field *,Check *);
    void (*surf)(Field *,u32,Anim *);
    void (*climb)(Field *,u32,Anim *);
    void (*whirlpool)(Field *,u32,Anim *);
    void *(*water)(Field *,u32,Anim *);
    int (*water_task)(Task *);
    void (*call)(Task *,int (*)(Task *),void *);
    void (*recall)(Field *);
    void (*play)(u32);
    u32 (*space)(u32);
};
#ifndef HM_HOST
_Static_assert(__builtin_offsetof(Field,load_type)==0x70 && __builtin_offsetof(Field,avatar)==0x40,"field");
_Static_assert(__builtin_offsetof(Ctx,base)==0x7c && __builtin_offsetof(Ctx,field)==0x80,"script");
_Static_assert(__builtin_offsetof(Task,owned)==0x14 && sizeof(Anim)==16 && sizeof(Route)==8,"task");
#endif

#endif
