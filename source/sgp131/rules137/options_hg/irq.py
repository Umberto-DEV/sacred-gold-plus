"""Attach a guarded VBlank key release observer. Apply after scene_source and all Guide inlines."""

import json
import re
from zlib import crc32


SOURCE = r'''
/* ScenePrefix::reserved is private to this transient instance. */
enum { VB_TASK,VB_ARM,VB_UP,VB_SERIAL,VB_EPOCH,VB_MODE,VB_REPEAT };
#define VB(n) (((volatile unsigned *)c->prefix.reserved)[n])
#ifndef VB_CREATE
#define VB_CREATE ((unsigned (*)(void (*)(unsigned,SceneCommon *),SceneCommon *,unsigned))0x0200E33Du)
#define VB_DESTROY ((void (*)(unsigned))0x0200E391u)
#define VB_KEY B_REG16(0x04000130u)
#define VB_SHARED B_REG16(0x027FFFA8u)
#define VB_Q SW(SC_SYS+0x1cu)
#define VB_ARENA(p,n) (!((p)&3u) && (p)>=0x02000000u && (p)<=0x02400000u-(n))
#endif
static void vb_irq(unsigned task,SceneCommon *c) {
 if(VB(VB_TASK)!=task || !VB(VB_ARM))return;
 unsigned shared=VB_SHARED;
 if(shared&0x8000u){VB(VB_ARM)=0;VB(VB_UP)=0;}
 else VB(VB_UP)|=(VB_KEY|shared)&VB(VB_ARM);
}
static inline __attribute__((always_inline)) void vb_epoch(SceneCommon *c) {
 unsigned irq=B_DISABLE();VB(VB_UP)=0;VB(VB_EPOCH)=++c->model_epoch;B_RESTORE(irq);
}
static unsigned vb_queue(void) {
 unsigned q=VB_Q;
 return VB_ARENA(q,0xb4+32*28) && B_REG16(q)==32 && SW(q+0x20)==q+0x34 && SW(q+0x24)==q+0xb4?q:0;
}
static unsigned vb_owned(SceneCommon *c,unsigned task) {
 unsigned q=vb_queue(),pool=q+0xb4;
 if(!q || task<pool || task>=pool+32*28)return 0;
 while(pool<task)pool+=28;
 return pool==task && SW(task)==q &&
  SW(task+16)==(unsigned)c && SW(task+20)==(unsigned)vb_irq;
}
static unsigned vb_drop(SceneCommon *c) {
 unsigned t=VB(VB_TASK);
 VB(VB_ARM)=0;
 if(!t || t==~0u)return 1;
 unsigned irq=B_DISABLE();
 unsigned ok=vb_owned(c,t);
 if(ok){VB_DESTROY(t);ok=!SW(t+16)&&!SW(t+20);if(ok)VB(VB_TASK)=0;}
 B_RESTORE(irq);
 return ok;
}
static unsigned vb_take(SceneCommon *c,unsigned ready,unsigned mode,
                        unsigned *mapped,unsigned *repeated) {
 unsigned irq=B_DISABLE(), t=VB(VB_TASK);
 if(!t && (ready&1u)){
  if(vb_queue())t=VB_CREATE(vb_irq,c,0);
  VB(VB_TASK)=t?t:~0u;
  if(t && !vb_owned(c,t)){B_RESTORE(irq);return 0;}
 }
 unsigned arm=VB(VB_ARM),up=VB(VB_UP),delay=VB(VB_REPEAT);
 VB(VB_ARM)=VB(VB_UP)=VB(VB_REPEAT)=0;
 unsigned held=c->sample.held;
 if(t && t!=~0u && (ready&1u) && held && !(held&(held-1)) && (held&0xbf3u)){
  unsigned shared=VB_SHARED;
  unsigned live=((VB_KEY|shared)^0x2fffu)&0x2fffu;
  if(!(shared&0x8000u) && held==live){
   unsigned serial=c->sample.serial;
   /* The local cadence belongs to one vertical key in a list. A real
      edge or an IRQ-confirmed release restarts its initial delay. */
   unsigned fast=(ready&2u) && (held&192u);
   unsigned policy=mode|(fast<<8);
   unsigned same=serial && serial-1==VB(VB_SERIAL) && VB(VB_EPOCH)==c->model_epoch && VB(VB_MODE)==policy;
   VB(VB_ARM)=held;VB(VB_SERIAL)=serial;VB(VB_EPOCH)=c->model_epoch;VB(VB_MODE)=policy;
   if(fast && (c->sample.pressed&held))VB(VB_REPEAT)=6;
   else if(same && arm==held && !(c->sample.pressed&held)){
    if((up || delay) && !vb_owned(c,t)){B_RESTORE(irq);return 0;}
    unsigned key=held&0xf2u;
    if(held==0x800u)key=mode==2?0x400u:0x800u;
    if(up&held){
     c->sample.pressed|=held&0x301u;*mapped|=key;
     delay=fast?6u:SW(SC_SYS+0x58u);
     c->sample.repeated&=~held;*repeated&=~(held|key);
    }else if(delay){
     c->sample.repeated&=~held;*repeated&=~(held|key);
     if(!--delay){
      c->sample.repeated|=held&0x301u;*repeated|=key;
      delay=fast?2u:SW(SC_SYS+0x54u);
     }
    }
    VB(VB_REPEAT)=delay;
   }
  }
 }
 B_RESTORE(irq);
 return 1;
}
'''


def _replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected one input anchor: {old[:90]}")
    return source.replace(old, new)


CRC_ORIGINAL = '''extern const unsigned hg_crc[256];
static unsigned rcrc(unsigned c,const volatile unsigned char *p,unsigned n) {
    while(n--)c=(c>>8)^hg_crc[(c^*p++)&255u];
    return c;
}
'''
CRC_COMPACT = '''extern const unsigned hg_crc[32];
static unsigned rcrc(unsigned c,const volatile unsigned char *p,unsigned n) {
    while(n--){unsigned b=(c^*p++)&255u;c=(c>>8)^hg_crc[b&15u]^hg_crc[16+(b>>4)];}
    return c;
}
'''


def crc_compatta(source):
    """Use a factored byte table, with the same polynomial and chaining convention."""
    full = [crc32(bytes([i]), 0xffffffff) ^ 0xffffffff for i in range(256)]
    low, high = full[:16], full[::16]
    if any((low[b & 15] ^ high[b >> 4]) != v for b, v in enumerate(full)):
        raise ValueError('CRC lookup decomposition')

    def asm(table):
        body = ('.pushsection .text,"ax",%progbits\n.balign 4\n.local hg_crc\n'
                '.type hg_crc,%object\nhg_crc:\n.word ' + ','.join(map(str, table)) +
                '\n.size hg_crc,.-hg_crc\n.popsection\n')
        return '__asm__(' + json.dumps(body) + ');\n'

    return _replace(source, asm(full) + '\n' + CRC_ORIGINAL,
                    asm(low + high) + '\n' + CRC_COMPACT)


def innesta(source, *, crc_compatto=False):
    """Return the alternate scene. No filesystem, ROM or emulator access."""
    close = 'static UiSceneResult sc_close(SceneCommon *c,unsigned reason) {'
    source = _replace(source, close, SOURCE + '''
static UiSceneResult sc_hold(SceneCommon *c,unsigned reason);
''' + close + '''
 if(!vb_drop(c))return sc_hold(c,54);''')
    hold = 'static UiSceneResult sc_hold(SceneCommon *c,unsigned reason) {'
    source = _replace(source, hold, hold + '\n (void)vb_drop(c);')
    exit_c = '  c->phase=SC_CLOSING;\n  if(c->acquired&SC_BG_ROOTS) {'
    source = _replace(source, exit_c, '  if(!vb_drop(c))return sc_hold(c,54);\n' + exit_c)

    opts = '  unsigned before=hg_tag(&a->model), prior=a->model.view, notice=a->model.notice;'
    source = _replace(source, opts, '''  unsigned eligible=fresh==PHYS_FRESH && !c->sample.flags && c->bg.front<2 &&
   a->model.view==SETTINGS_ROOT && !a->model.notice && !a->model.awaiting_apply && !a->model.release_gate;
  if(!vb_take(c,eligible?3u:0u,mode,&mapped,&repeated))return sc_hold(c,54);
''' + opts)
    guide = '  result=sc_guide_input(a,fresh,c->bg.front>=2,mapped,repeated,mode);'
    source = _replace(source, guide, '''  unsigned eligible=fresh==PHYS_FRESH && !c->sample.flags && c->bg.front<2 && !a->model.release_gate;
  unsigned cadence=eligible?(a->model.cursor.depth<2?3u:1u):0u;
  if(!vb_take(c,cadence,mode,&mapped,&repeated))return sc_hold(c,54);
''' + guide)
    source = _replace(source, 'if(changed) {if(c->model_epoch==~0u)return sc_close(c,30);++c->model_epoch;}',
                      '''if(changed) {
  if(c->model_epoch==~0u)return sc_close(c,30);
  vb_epoch(c);
 }''')
    if re.search(r'SW\(SC_SYS\+0x30\)\s*=(?!=)', source):
        raise ValueError("Frame-counter write survived")
    if crc_compatto:
        source = crc_compatta(source)
    return source
