"""Localized rows for the session-only walking speed setting."""
import struct
from ndspy.narc import NARC
from sgp131 import guide_content, ui_compile as ui
from sgp131.ui_compile import require, sha


BANK = 0x023CF500
MODE = 0x023CF800
LABELS = {
    'IT': ('Andatura', 'Normale', 'Tieni R', 'Rapida',
           'Solo per questa sessione.', 'A piedi, dopo i primi passi.',
           'Tieni R per andare al doppio.', 'Rapida funziona anche senza R.'),
    'EN': ('Walk speed', 'Normal', 'Hold R', 'Fast',
           'For this session only.', 'After a few steps on foot.',
           'Hold R to double your speed.', 'Fast works without holding R.'),
    'FR': ('Vitesse', 'Normale', 'Maintenir R', 'Rapide',
           'Pour cette session seulement.', 'À pied, après quelques pas.',
           'Maintiens R pour le mode ×2.', 'Rapide active le ×2 sans R.'),
    'ES': ('Velocidad', 'Normal', 'Mantén R', 'Rápida',
           'Solo para esta sesión.', 'A pie, tras los primeros pasos.',
           'Mantén R para ir al doble.', 'Rápida funciona sin pulsar R.'),
    'DE': ('Lauftempo', 'Normal', 'R halten', 'Schnell',
           'Nur für diese Sitzung.', 'Zu Fuß nach ein paar Schritten.',
           'Halte R für doppeltes Tempo.', 'Schnell geht auch ohne R.'),
}


def encode(lines, table, widths):
    require(len(lines) == 8 and len(widths) == 509, 'pace catalogue')
    result = bytearray()
    pixels = []
    for i, line in enumerate(lines):
        codes = [table.get(c, 0) for c in line]
        require(0 < len(codes) < 48 and all(
            0 < c <= 509 and 0 < widths[c-1] <= 16 for c in codes), 'pace glyph')
        width = sum(widths[c-1] for c in codes)
        require(width <= (96 if 1 <= i <= 3 else 216), f'pace row {i}: {width} px')
        pixels.append(width)
        result.extend(struct.pack(f'<{len(codes)+1}H', *codes, 65535).ljust(96, b'\0'))
    require(pixels[0] + max(pixels[1:4]) + 6 <= 210, 'pace columns')
    require(len(result) == MODE-BANK, 'pace bank')
    return bytes(result)


def labels(image, language, charmap):
    require(language in LABELS, 'pace language')
    require(sha(charmap.read_bytes()) == guide_content.CHARMAP_SHA256, 'pace charmap')
    codec = ui.module(ui.SOURCE/'features/options/tools/codifica_testo.py', 'pace_codec')
    table, _ = codec.carica_charmap(charmap)
    return encode(LABELS[language], table, NARC(image.file(145)).files[0][0x7f50:])
