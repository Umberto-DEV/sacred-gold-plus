"""Three localized pages of the Summary Guide, using the native font 0."""
from hashlib import sha256
from pathlib import Path
import struct

TEXT = 0x01FF9B70
TEXT_SIZE = 1104
LIMITS = (150, 206, 206, 206) * 3 + (206,) * 3 + (54, 50, 45, 45, 48, 0, 24, 24, 24)

# Page 3 has two bodies. The installed reader checks raw physical keys,
# so L and R keep their usual functions even when L=A is selected.
PAGES = {
    'IT': (
        ('Valori individuali',
         'Con un Tappo d’argento scegli',
         'un IV e lo imposti da 0 a 31.',
         'Il Tappo d’oro li porta tutti a 31.'),
        ('Allenamento',
         'Gli EV migliorano i parametri.',
         'In Sfida o con Guadagni EV su No',
         'i Pokémon non ottengono nuovi EV.'),
        ('Nel Riepilogo',
         'L mostra gli EV e R gli IV.',
         'SELECT mostra di nuovo i parametri.',
         'Funziona anche nei Box.'),
        'Funziona anche con L=A.',
        ('GUIDA', 'Indietro', 'Avanti', 'Fine', 'Esci'),
    ),
    'EN': (
        ('Individual values',
         'With a Silver Cap, you can set',
         'one IV to any value from 0 to 31.',
         'A Gold Cap sets all six IVs to 31.'),
        ('Training',
         'EVs boost your Pokémon’s stats.',
         'Pokémon can’t earn EVs in Challenge',
         'or with EV gains set to Off.'),
        ('On the summary screen',
         'Press L to see EVs and R to see IVs.',
         'Press SELECT to see stats again.',
         'This also works in the PC.'),
        'This also works with L=A.',
        ('GUIDE', 'Back', 'Next', 'Done', 'Close'),
    ),
    'FR': (
        ('Valeurs individuelles',
         'La Capsule d’Argent te permet',
         'de fixer un IV entre 0 et 31.',
         'La Capsule d’Or met les six IV à 31.'),
        ('Entraînement',
         'Les EV améliorent les stats.',
         'Tes Pokémon ne gagnent pas d’EV',
         'en Défi ou avec Gain d’EV sur Non.'),
        ('Dans le résumé',
         'L affiche les EV et R les IV.',
         'SELECT réaffiche les stats.',
         'Ces touches marchent aussi sur le PC.'),
        'Ces touches marchent aussi avec L=A.',
        ('GUIDE', 'Retour', 'Suite', 'Fin', 'Quitter'),
    ),
    'ES': (
        ('Valores individuales',
         'Con una Chapa Plateada, elige',
         'un IV y ajústalo de 0 a 31.',
         'La Chapa Dorada pone los seis a 31.'),
        ('Entrenamiento',
         'Los EV mejoran las características.',
         'En Desafío o con Ganar EV en No,',
         'tus Pokémon no ganan EV.'),
        ('En el resumen',
         'L muestra los EV y R los IV.',
         'SELECT muestra las características.',
         'También funciona en el PC.'),
        'También funciona con L=A.',
        ('GUÍA', 'Atrás', 'Seguir', 'Fin', 'Salir'),
    ),
    'DE': (
        ('Individuelle Werte',
         'Ein Silberkronkorken setzt einen',
         'DV auf 0 bis 31, ein Goldkronkorken',
         'alle sechs auf 31.'),
        ('Training',
         'FP verbessern die Statuswerte.',
         'Bei „Herausforderung“ oder mit',
         'FP-Gewinn auf Aus gibt es keine FP.'),
        ('Im Bericht',
         'L zeigt die FP und R die DV.',
         'SELECT zeigt wieder die Statuswerte.',
         'Das geht auch am PC.'),
        'Das geht auch mit L=A.',
        ('RATGEBER', 'Zurück', 'Weiter', 'Fertig', 'Ende'),
    ),
}


def lines(lang):
    if lang not in PAGES:
        raise ValueError('Summary Guide language')
    iv, ev, keys, alt, controls = PAGES[lang]
    if (any(len(page) != 4 for page in (iv, ev, keys)) or len(controls) != 5
            or not alt or alt == keys[3]):
        raise ValueError('Summary Guide pages')
    return (*iv, *ev, *keys, keys[1], keys[2], alt, *controls, '', '1/3', '2/3', '3/3')


def _encode(words, table, widths):
    if len(widths) != 509 or len(words) != len(LIMITS):
        raise ValueError('Summary Guide geometry')
    data = bytearray(96)
    offsets = {}
    for i, (word, limit) in enumerate(zip(words, LIMITS)):
        if bool(word) != (i != 20) or word.strip() != word:
            raise ValueError(f'Summary Guide line {i}')
        codes = [table.get(c, 0) for c in word]
        if not all(0 < c <= 509 and 0 < widths[c-1] <= 16 for c in codes):
            raise ValueError(f'Summary Guide glyph on line {i}')
        width = sum(widths[c-1] for c in codes)
        if width > limit:
            raise ValueError(f'Summary Guide {i} uses {width} px of {limit}')
        if word not in offsets:
            offsets[word] = len(data)
            data.extend(struct.pack(f'<{len(codes) + 1}H', *codes, 0xFFFF))
        struct.pack_into('<H', data, 2*i, offsets[word])
        struct.pack_into('<H', data, 48+2*i, width)
    if len(data) > TEXT_SIZE:
        raise ValueError('Summary Guide text capacity')
    return bytes(data).ljust(TEXT_SIZE, b'\0')


def pack(lang, charmap, widths):
    from sgp131 import guide_content, ui_compile
    charmap = Path(charmap)
    if sha256(charmap.read_bytes()).hexdigest() != guide_content.CHARMAP_SHA256:
        raise ValueError('Summary Guide character map')
    codec = ui_compile.module(ui_compile.SOURCE / 'features/options/tools/codifica_testo.py',
                              'summary_guide_codec')
    table, _ = codec.carica_charmap(charmap)
    return _encode(lines(lang), table, widths)
