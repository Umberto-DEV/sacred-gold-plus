#ifndef RULE_MENU_ABI_H
#define RULE_MENU_ABI_H

enum { A=1, B=2, RIGHT=16, LEFT=32, UP=64, DOWN=128, X=1024 };
#define WORD(addr) (*(volatile unsigned *)(addr))
#define ACTIVE WORD(0x023D9F88u)
#define SAVE WORD(0x021D2228u)
#define HELD WORD(0x021D1150u)
#define KEYS WORD(0x021D1154u)
#define D1_LOAD (*(volatile u8 *)0x023D8703u)
#define D1_GUARD (*(volatile u8 *)0x023D8704u)
#define EDITOR ((Session *)0x023CB0CCu)
#define TEXT ((const u8 *)0x023CAD40u)
#define WIN ((void *)0x023D9F9Cu)
#define STRING (*(void **)0x023D9F90u)

#define CALL(addr,type) ((type)((addr)|1u))
#define NATIVE CALL(0x023D9EA2u,int (*)(void *,u32 *))
#define GUARD_EV(s) CALL(0x023C8E20u,u32 (*)(const void *,u32))((const void *)(s),1)
#define SOUND() CALL(0x0200604Cu,void (*)(u32))(1500u)
#define REDRAW() CALL(0x023D99F8u,void (*)(void))()
#define PRESENT() CALL(0x0201D578u,void (*)(void *))(WIN)
#define CLEAR(win) CALL(0x0201D978u,void (*)(void *,int))(win,255)
#define WIDTH(str) CALL(0x02002F30u,u32 (*)(u32,void *,u32))(0,str,0)
#define PRINT(win,str,x,y,color) CALL(0x020200FCu,u32 (*)(void *,u32,void *,u32,u32,u32,u32,void *)) \
    (win,0,str,x,y,255,color,0)

#endif
