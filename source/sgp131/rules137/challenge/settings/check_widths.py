"""Build a synthetic text directory for the settings renderer."""
import struct

from sgp131 import ui_copy
from . import geometry
from .geometry import menu, pace


def directory(lines):
    """The host renderer consumes the sorted directory and text runs only."""
    data = bytearray(104+8*len(lines))
    struct.pack_into('<II',data,96,104,len(lines))
    for i,(ident,seq) in enumerate(sorted(lines.items())):
        struct.pack_into('<HHI',data,104+8*i,ident,len(seq),len(data))
        data.extend(struct.pack(f'<{len(seq)}H',*seq))
    return data


def layout(copy,locale,widths,table,encode):
    lines,_ = ui_copy.encode_catalogue(copy,locale,encode,widths)
    bank = menu.encode(menu.lines(locale),table,widths).ljust(menu.TEXT_CAPACITY,b'\0')
    walk = pace.encode(pace.LABELS[locale],table,widths)
    return geometry.check_payload(widths,bank,walk,directory(lines))
