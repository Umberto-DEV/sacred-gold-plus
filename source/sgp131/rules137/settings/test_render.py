from .variant import controller, local
from .test_settings import run
import unittest
from ..menu.rule_menu import LABELS

def host(body):
    body=body.replace('if(!sr_footer(p,r->catalog,SGP_UI_FOOTER_INFO))return 0;', 'p->pool_used+=24;')
    body=body[:body.index('static unsigned sr_ram')] + '''
static unsigned sr_ram(const void *p,unsigned n,unsigned a){ return p && n && a; }
static unsigned sr_overlap(const void *a,unsigned an,const void *b,unsigned bn){
 return a==b && an && bn;
}
''' + body[body.index('static unsigned sr16'):]
    tables=','.join('{'+','.join(str(len(s)) for s in t)+'}' for t in LABELS.values())
    mock='''
static unsigned lang;
static unsigned mock(unsigned id,unsigned short *out,unsigned capacity) {
 static const unsigned n[5][45]={TABLES};
 if(id>=45 || n[lang][id]>=capacity) return 0;
 for(unsigned i=0;i<n[lang][id];i++)out[i]=1;
 out[n[lang][id]]=65535;
 return n[lang][id]+1;
}
#define RULE_TEXT mock
'''.replace('TABLES',tables)
    return run(controller()+mock+body+local('test_render.c'))

class Render(unittest.TestCase):
    def test_sheets(self):
        from . import variant
        host(variant.render_header()+variant.render(0))

if __name__=='__main__':unittest.main()
