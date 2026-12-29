from .variant import controller, local
from .test_settings import run
import unittest
from ..menu.rule_menu import LABELS
from . import pace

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
static unsigned short walking[8*48];
#define PACE_TEXT walking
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
    def test_pace_bank(self):
        import struct
        self.assertEqual(set(pace.LABELS),set(LABELS))
        widths=bytes([6])*509
        for rows in pace.LABELS.values():
            table={ch:i for i,ch in enumerate(sorted(set(''.join(rows))),1)}
            encoded=pace.encode(rows,table,widths)
            self.assertEqual(len(encoded),0x300)
            for line,words in zip(rows,struct.iter_unpack('<48H',encoded)):
                expected=tuple(table[c] for c in line)+(65535,)
                self.assertEqual(words,expected+(0,)*(48-len(expected)))
            for bad in [rows[:-1],('x'*48,*rows[1:]),(rows[0],rows[1]*4,*rows[2:])]:
                with self.assertRaises(ValueError):
                    pace.encode(bad,table,widths)
            for table_,widths_ in (({},widths),(table,bytes(509)),(table,bytes([16])*509)):
                with self.assertRaises(ValueError):
                    pace.encode(rows,table_,widths_)

    def test_sheets(self):
        from . import variant
        host(variant.render_header()+variant.render(0))

if __name__=='__main__':unittest.main()
