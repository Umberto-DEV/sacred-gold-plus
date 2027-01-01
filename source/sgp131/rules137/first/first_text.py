"""Shared New Game and Continue text. Keep choices in the controller's order."""
from hashlib import sha256
from pathlib import Path
import struct

from ndspy.narc import NARC

from localization.catalogue import ui_catalogue
from sgp131 import guide_content, release_137, ui_compile
from sgp131.rules137.challenge.menu import rule_menu
from sgp131.rules137.options_hg.input import testi


TEXT = 0x023D7500
TEXT_SIZE = 1536
TEXT_CAPACITY = TEXT_SIZE - 64  # Reserve the tail for the renderer palette.
COUNTS = (2, 2, 3, 4, 2, 2, 2, 2, 20, 5, 2, 3)
BOTH = {'IT': 'Entrambi', 'EN': 'Both', 'FR': 'Les deux', 'ES': 'Ambos', 'DE': 'Beide'}

TITLE = {
    'IT': 'Opzioni Plus', 'EN': 'Plus Options', 'FR': 'Options Plus',
    'ES': 'Opciones Plus', 'DE': 'Plus-Optionen',
}

# One line per row. The same panel serves New Game and Continue without Plus data.
HINTS = {
    'IT': (
        'Plus potenzia gli Allenatori.',
        'Plus alza i livelli dei selvatici.',
        'In Sfida si lotta con 31 IV e 0 EV.',
        'I tuoi Pokémon mantengono gli IV.',
        'Vale solo per gli Allenatori rivali.',
        'Conservi gli EV già ottenuti.',
        'Vale solo per gli Allenatori rivali.',
        'Con Custom puoi riusare le MT.',
        'Scegli la cornice dei dialoghi.',
        'Cambia lo sfondo di Opzioni e Guida.',
        'I Pokémon si muovono tra le mosse.',
        'Scegli una connessione Wi-Fi del DS.',
    ),
    'EN': (
        'Plus makes Trainers tougher.',
        'Plus raises wild Pokémon levels.',
        'Challenge battles use 31 IVs, 0 EVs.',
        'Only affects Pokémon you get later.',
        'Only affects opposing Trainers.',
        'You keep your current EVs.',
        'Only affects opposing Trainers.',
        'Custom lets you reuse TMs.',
        'Choose a frame for dialogue boxes.',
        'Set the Options and Guide color.',
        'Pokémon move between attacks.',
        'Choose a DS Wi-Fi connection.',
    ),
    'FR': (
        'Plus rend les Dresseurs plus forts.',
        'Plus relève le niveau des sauvages.',
        'En Défi, combats à 31 IV et 0 EV.',
        'Tes Pokémon gardent leurs IV.',
        'Dresseurs adverses uniquement.',
        'Tu gardes les EV déjà gagnés.',
        'Dresseurs adverses uniquement.',
        'En mode Perso, réutilise tes CT.',
        'Choisis le cadre des dialogues.',
        'Fond des Options et du Guide.',
        'Les Pokémon bougent en combat.',
        'Choisis une connexion Wi-Fi de la DS.',
    ),
    'ES': (
        'Plus refuerza a los Entrenadores.',
        'Plus sube el nivel de los salvajes.',
        'En Desafío luchas con 31 IV y 0 EV.',
        'Tus Pokémon conservan sus IV.',
        'Solo para Entrenadores rivales.',
        'Conservas los EV que ya tienes.',
        'Solo para Entrenadores rivales.',
        'Con A medida reutilizas las MT.',
        'Elige el marco de los diálogos.',
        'Cambia el fondo de Opciones y Guía.',
        'Se mueven entre ataques.',
        'Elige una conexión Wi-Fi de la DS.',
    ),
    'DE': (
        'Plus macht die Trainer stärker.',
        'Höhere Level für wilde Pokémon.',
        'Herausforderung mit 31 DV und 0 FP.',
        'Deine Pokémon behalten ihre DV.',
        'Nur für gegnerische Trainer.',
        'Bisherige FP bleiben erhalten.',
        'Nur für gegnerische Trainer.',
        'Mit Eigene nutzt du TMs mehrmals.',
        'Wähle einen Rahmen für Dialoge.',
        'Farbe für Optionen und Ratgeber.',
        'Pokémon bewegen sich im Kampf.',
        'Wähle eine Wi-Fi-Verbindung des DS.',
    ),
}


def require(ok, message):
    if not ok:
        raise ValueError('First setup: ' + message)


def lines(lang):
    """Return labels, hints, warnings and values as addressed by first_text.h."""
    require(lang in TITLE, 'unsupported language')
    words = {entry['name']: entry['text'][lang] for entry in ui_catalogue()['entries']}
    for key, values in testi.LABELS.items():
        if lang in values:
            words[key] = values[lang]
    rules = rule_menu.lines(lang)
    colors = testi.COLORS[lang]
    labels = [words['ROW_DIFFICULTY'], words['ROW_WILD'], *rules[3:9],
              words['ROW_FRAME'], colors[0], words['ROW_ANIMATION'], words['ROW_WIFI']]
    if lang == 'ES':
        labels[4], labels[6] = 'IV rivales', 'EV rivales'
    choices = (
        (words['VALUE_NORMAL'], words['VALUE_PLUS']),
        (words['VALUE_WILD_NORMAL'], words['VALUE_PLUS']),
        (rules[9], rules[10], rules[45]),
        (*rules[12:15], BOTH[lang]),
        (rules[12], rules[16]),
        (rules[17], rules[18]),
        (rules[12], rules[19]),
        (rules[11], rules[10]),
        tuple(words[f'FRAME_{i:02}'] for i in range(1, 21)),
        colors[1:],
        (words['VALUE_OFF'], words['VALUE_ON']),
        (words['VALUE_ORIGINAL'], words['VALUE_CONN2'], words['VALUE_CONN3']),
    )
    require(len(labels) == len(HINTS[lang]) == 12 and tuple(map(len, choices)) == COUNTS, 'row counts')
    return (TITLE[lang], f'SGP v{release_137.VERSION}', *labels, *HINTS[lang], *rules[40:44],
            *(text for group in choices for text in group))


def encode(lang, table, widths):
    """Store the first choice index of each row, then offsets, then zero-ended 8-bit runs."""
    strings = lines(lang)
    require(len(strings) == 79 and len(widths) == 509, 'catalogue')
    result = bytearray([30])
    for n in COUNTS:
        result.append(result[-1] + n)
    require(result[-1] == len(strings), 'choice ranges')
    result += bytes(1 + 2 * len(strings))
    seen = {}
    for i, line in enumerate(strings):
        codes = [table.get(c, 0) for c in line]
        require(0 < len(codes) < 48 and all(256 < g <= 509 and 0 < widths[g-1] <= 16 for g in codes),
                f'glyphs or length at {i}')
        width = sum(widths[g-1] for g in codes)
        limit = 76 if i == 0 else 58 if i == 1 else 103 if i < 14 else 196 if i < 30 else 84
        if lang == 'DE' and i == result[2] + 2:
            limit = 90  # Keep Herausforderung as in Options.
        require(width <= limit, f'{lang} line {i} uses {width} px of {limit}')
        if line not in seen:
            seen[line] = len(result)
            result.extend(g - 256 for g in codes)
            result.append(0)
        struct.pack_into('<H', result, 14 + 2 * i, seen[line])
    require(len(result) <= TEXT_CAPACITY, 'text capacity')
    return bytes(result)


def pack_text(image, lang, charmap):
    charmap = Path(charmap)
    require(sha256(charmap.read_bytes()).hexdigest() == guide_content.CHARMAP_SHA256, 'charmap')
    codec = ui_compile.module(ui_compile.SOURCE / 'features/options/tools/codifica_testo.py',
                              'first_text_codec')
    table, _ = codec.carica_charmap(charmap)
    widths = NARC(image.file(145)).files[0][0x7f50:]
    return encode(lang, table, widths).ljust(TEXT_SIZE, b'\0')
