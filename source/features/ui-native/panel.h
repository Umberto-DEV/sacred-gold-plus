#ifndef SGP_UI_PANEL_H
#define SGP_UI_PANEL_H
#include "bg.h"

/* A checked draw plan owns a 30 x 22 tile window. These helpers paint its
 * selected rows in RAM, leaving untouched tiles and the visible page alone. */
/* Native font jobs and the background share 16 entries on MAIN. */
static void ui_palette(unsigned short *p) {
 p[0]=0;p[1]=0x6fff;p[2]=0x3125;p[3]=0x5da2;
 p[4]=0x2bff;p[5]=0x49a8;p[6]=0x56b5;p[7]=0x35ad;
 p[8]=0x18df;p[9]=0x6ad2;p[10]=0x7fff;p[11]=0x6249;
 p[12]=0x3adf;p[13]=0x7f97;p[14]=0x48e2;p[15]=0x7ffb;
}

static void ui_pixel(UiNativeWindow16 *w,unsigned x,unsigned y,unsigned color) {
 unsigned off=((y>>3)*30+(x>>3))*32+(y&7)*4+((x&7)>>1),shift=(x&1)*4;
 unsigned char *p=(unsigned char *)w->pixels+off;
 *p=(unsigned char)((*p&~(15u<<shift))|(color<<shift));
}

/* One little-endian 4bpp tile scanline is one aligned word. Only
 * the first and last tiles may share pixels with another control. */
static void ui_rect(UiNativeWindow16 *w,unsigned x,unsigned y,unsigned width,unsigned height,
                    unsigned fill,unsigned edge,unsigned mask) {
 unsigned last=x+width-1;
 unsigned firstMask=~0u<<((x&7)*4),lastMask=~0u>>((7-(last&7))*4);
 for(unsigned py=y;py<y+height;++py)if(mask&(1u<<(py>>3))) {
  unsigned border=edge && (py==y || py+1==y+height);
  unsigned word=(border?edge:fill)*0x11111111u;
  unsigned *line=(unsigned *)w->pixels+(py>>3)*240+(py&7);
  unsigned *a=line+(x&~7u),*b=line+(last&~7u);
  unsigned bits=a==b?firstMask&lastMask:firstMask;
  *a=(*a&~bits)|(word&bits);
  if(a!=b) {
   for(a+=8;a<b;a+=8)*a=word;
   *b=(*b&~lastMask)|(word&lastMask);
  }
  if(edge && !border){ui_pixel(w,x,py,edge);ui_pixel(w,last,py,edge);}
 }
}

/* Shared blue rim, lit on the left. Frame previews keep their own palette. */
static void ui_panel_line(UiNativeWindow16 *w,unsigned y,unsigned inner,unsigned preview) {
 unsigned *line=(unsigned *)w->pixels+(y>>3)*240+(y&7);
 unsigned word=inner*0x11111111u;
 line[0]=preview?word:(word&0xffff0000u)|0x3fe2;
 for(unsigned tile=1;tile<29;++tile)line[tile*8]=word;
 line[232]=preview?word:(word&0xffffu)|0x2e3b0000u;
}
#endif
