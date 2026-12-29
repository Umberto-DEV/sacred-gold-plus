/* Engine calls live in ARM9 except draw/give, only used inside Bag (ov15),
 * and recall, only reached after restoring the field. */
struct Calls {
    u32 (*check)(Check *);
    void *(*actor)(void *,u32);
    void (*release)(void *);
    int (*ready)(void);
    Callback back;
    Gear *(*map)(Field *,int);
    void *(*party)(Field *,Check *,u32);
    Callback fly;
    int (*recall)(Field *);
    u32 (*spawn)(u32);
    int (*seen)(void *,u32,u32);
    void (*draw)(App *,u8 *);
    int (*give)(App *);
    Point points[27];
};
_Static_assert(sizeof(struct Calls)==216,"flight bindings");
#define API ((const struct Calls *)FLY_ABI)
#define POINTS (API->points)
#define LABEL ((const void *)(API+1))
#define CHECK (API->check)
#define ACTOR (API->actor)
#define RELEASE (API->release)
#define READY (API->ready)
#define BAG_RETURN (API->back)
#define OPEN_MAP (API->map)
#define OPEN_PARTY (API->party)
#define NATIVE (API->fly)
#define RECALL (API->recall)
#define SPAWN (API->spawn)
#define SEEN(s,n) API->seen(FN(0x020503D0,void *,void *)(s),2,n)
#define DRAW (API->draw)
#define GIVE (API->give)

#define FN(a,r,...) ((r (*)(__VA_ARGS__))((a)|1u))
#define RULES FN(0x023CA600,u32,void)
#define ALLOC FN(0x0201AA8C,void *,u32,u32)
#define FREE FN(0x0201AB0C,void,void *)
#define RELOAD FN(0x020505C0,void,Field *)
#define ORIGINAL FN(0x0206809C,void,Use *,Check *)
#define OPEN_BAG FN(0x0203E3FC,View *,Field *,ItemCheck *)
#define PARTY_RETURN FN(0x0203CA9C,int,Task *)
#define STATE(a) (*(u32 *)((u8 *)(a)+24))
#define X FN(0x0205C67C,u32,void *)
#define Z FN(0x0205C688,u32,void *)
#define UNPAUSE FN(0x0205F5A4,void,void *)
