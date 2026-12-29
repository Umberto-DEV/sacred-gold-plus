/* Compile the exact Settings control flow with a host-sized address type.
 * Every case starts in the resource poll with no outstanding lease. */
#include <assert.h>
#include <stdint.h>
enum {SC_UIR_WAIT=2, SC_GUIDE_START, SC_GUIDE_WAIT, SC_LEASES, SC_OWNER=1, SC_UIR=2};
enum {UI_SCENE_MORE, UI_SCENE_HOLD, CLOSED, ACQUIRE, LATER};
enum {UI_RES_ERROR, UI_RES_MORE, UI_RES_HELD, UI_RES_OK, UI_RES_READY};
typedef struct {unsigned phase,root,published,cancelled,failed; void *heap;} Reader;
typedef struct {unsigned acquired,phase; Reader resource;} Scene;
typedef struct {unsigned role,flags,physical_token; uintptr_t heap_token,app;} Context;
static unsigned outcome,irq,ok_context,ok_app,can_release,calls;
static unsigned rio(void){return irq;}
static unsigned sc_context(Context *x,unsigned *s){return x && s && ok_context;}
static unsigned sc_app(Context *x){return x && ok_app;}
static unsigned ui_res_can_release(Reader *r){return r && can_release;}
static unsigned sc_close(Scene *c,unsigned reason){assert(c && reason==6);return CLOSED;}
static unsigned sc_hold(Scene *c,unsigned reason){assert(c && reason==5);return UI_SCENE_HOLD;}
static Context *active;
static Scene *scene;
static unsigned mutation;
static unsigned ui_res_pump(Reader *r,unsigned cap){assert(r && cap==16);++calls;
 if(mutation==1)active->app=0;
 if(mutation==2)active->role=2;
 if(mutation==3)scene->phase=SC_LEASES;
 return outcome;}
static unsigned dispatch(Context *x,Scene *c,void *h,unsigned *step){
 unsigned result;
 switch(c->phase){
 /* POLL */
 case SC_GUIDE_START:return LATER;
 /* ACQUIRE */
 return ACQUIRE;
 default:return UI_SCENE_HOLD;
 }
}
int main(void){
 int heap;
 for(unsigned i=0;i<25;++i){
  Scene s={3,SC_UIR_WAIT,{UI_RES_READY,1,0,0,0,&heap}};
  Context x={1,0,0,(uintptr_t)&heap,(uintptr_t)&s};
  unsigned n=1,want=UI_SCENE_HOLD;
  irq=ok_context=ok_app=can_release=1; calls=0;outcome=UI_RES_OK;
  active=&x;scene=&s;mutation=0;
  switch(i){
  case 0:want=ACQUIRE;break;
  case 1:x.role=2;want=UI_SCENE_MORE;break;
  case 2:outcome=UI_RES_MORE;want=UI_SCENE_MORE;break;
  case 3:outcome=UI_RES_ERROR;want=CLOSED;break;
  case 4:outcome=UI_RES_HELD;break;
  case 5:irq=0;want=UI_SCENE_MORE;break;
  case 6:ok_context=0;break;
  case 7:ok_app=0;break;
  case 8:x.physical_token=1;break;
  case 9:n=0;break;
  case 10:x.app=0;break;
  case 11:x.heap_token=0;break;
  case 12:s.acquired=SC_UIR;break;
  case 13:s.resource.phase=0;break;
  case 14:s.resource.root=0;break;
  case 15:s.resource.published=1;break;
  case 16:s.resource.heap=0;break;
  case 17:can_release=0;break;
  case 18:s.resource.cancelled=1;want=CLOSED;break;
  case 19:s.resource.failed=1;want=CLOSED;break;
  case 20:x.flags=1;break;
  case 21:case 22:case 23:mutation=i-20;break;
  case 24:irq=0;want=UI_SCENE_MORE;break;
  }
  assert(dispatch(&x,&s,&heap,&n)==want && calls==1);
  if(i==0)assert(s.phase==SC_LEASES);
  if(i==1)assert(s.phase==SC_GUIDE_START);
  if(i==2)assert(s.phase==SC_UIR_WAIT);
  if(i==24){irq=1;ok_context=0;assert(dispatch(&x,&s,&heap,&n)==UI_SCENE_HOLD && calls==1);}
  if(i==5){irq=1;assert(dispatch(&x,&s,&heap,&n)==ACQUIRE && calls==1);}
 }
 return 0;
}
