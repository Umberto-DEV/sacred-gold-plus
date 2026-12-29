"""Pack the 30 authored Settings footer descriptors for the bounded overlay."""
import json
import re
import struct

BLOCK = re.compile(r'switch\(variant\)\{\s*(case 0:.*)default:return 0;\}')
WORDS = ''.join(r'p\[' + str(i) + r'\]=(0x[0-9a-f]{8})u;' for i in range(7))


def unpacked(body):
    matches = BLOCK.findall(body)
    if len(matches) != 1:
        raise ValueError('footer cases')
    rows = matches[0].strip().split('case ')
    if len(rows) != 31 or rows[0]:
        raise ValueError('footer count')
    result = []
    for i, row in enumerate(rows[1:]):
        match = re.fullmatch(str(i) + ': ' + WORDS + 'return 1;', row.strip())
        if not match:
            raise ValueError('footer words')
        result.append(struct.pack('<7I', *(int(x, 16) for x in match.groups())))
    return result


def pack(rows):
    # The catalog has six forms in five languages. The leading index maps
    # each variant to its own form and count, followed by one byte per run.
    data = bytearray(len(rows))
    for variant, row in enumerate(rows):
        identity, units, count = row[:3]
        if identity != 81 + variant // 5 or not 1 <= count <= 8 or any(row[3+3*count:]):
            raise ValueError('footer header or padding')
        data[variant] = len(data)
        data.append((identity - 81) * 16 + count)
        at = 0
        for start, width, button in struct.iter_unpack('BBB', row[3:3+3*count]):
            if start != at or not 1 <= width <= 32 or button > 4 or (button and width != 1):
                raise ValueError('footer span')
            data.append(32 + button if button else width)
            at += width + (1 if button else 2)
        if at - (0 if button else 1) != units:
            raise ValueError('footer units')
    return bytes(data)


DECODE = """if(variant>=30)return 0;
 const unsigned char *q=sgp_footer+sgp_footer[variant];
 unsigned form=*q++,n=form&15,at=0,end=0;
 for(unsigned i=0;i<7;++i)p[i]=0;
 unsigned char *d=(unsigned char *)p;
 d[0]=81+(form>>4);d[2]=n;
 for(unsigned i=0;i<n;++i){
  unsigned v=*q++,button=v>32?v-32:0,width=button?1:v;
  d[3+i*3]=at;d[4+i*3]=width;d[5+i*3]=button;
  end=at+width;at=end+(button?1:2);
 }
 d[1]=end+1;
 return 1;"""


def compact(body, *, host=False):
    data = pack(unpacked(body))
    values = ','.join(map(str, data))
    if host:
        table = 'static const unsigned char sgp_footer[]={' + values + '};\n'
    else:
        # The overlay loader accepts only the self-contained text section.
        asm = ('.pushsection .text,"ax",%progbits\n.balign 4\n.local sgp_footer\n'
               '.type sgp_footer,%object\nsgp_footer:\n.byte ' + values +
               '\n.size sgp_footer,.-sgp_footer\n.balign 4\n.popsection\n')
        table = '__asm__(' + json.dumps(asm) + ');\nextern const unsigned char sgp_footer[];\n'
    return table + BLOCK.sub(DECODE, body)
