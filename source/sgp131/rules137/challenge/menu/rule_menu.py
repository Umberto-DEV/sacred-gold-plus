"""Oak hook and one resident text bank for both rule editors."""
from hashlib import sha256
from pathlib import Path
import struct
import tempfile

START, SCRATCH, END = 0x023CA600, 0x023CB0CC, 0x023CB0E0
TEXT, TEXT_LIMIT = 0x023DD280, 0x023DD700
TEXT_CAPACITY = TEXT_LIMIT - TEXT
CALLBACK = 0x023D9F54
# 0..2 entry, title and cursor; 3..8 rows; 9..19 options; 20..26 EV/IV help;
# 27..29 commands; 30..33 original, 34..39 custom; 40..44 refusals.
# 45..49 Challenge (Settings forwards 53..57 after its local pace strings).
LABELS = {
    'IT': (
        'X  Regole', 'Regole', '→',
        'EV e IV', 'IV massimi', 'IV allenatori', 'Guadagni EV', 'EV allenatori', 'MT e MN',
        'Standard', 'Custom', 'Originale', 'Normali', 'Starter', 'Catture',
        'Starter+Catture', '31', 'Sì', 'No', '0',
        'Standard / Custom / Sfida', '31 IV in ogni statistica.',
        'Solo gli Allenatori avversari.', 'Conservi gli EV già ottenuti.',
        'Solo gli Allenatori avversari.', 'Starter già scelto.', 'Solo le prossime catture.',
        'A  OK    B  Annulla', 'A  Apri    B  Annulla', 'Conferma',
        'Ogni MT si consuma con l’uso.', 'Per usare le MN sul campo,',
        'insegnale a un Pokémon.', 'A 99, scegli DAI per fare spazio.',
        'Le MT non si consumano.', 'Usa le MN senza insegnarle.',
        'Servono MN e medaglia.', 'Per volare, scegli Vola',
        'sulla MN02 nella Borsa.', 'A 99, scegli DAI per fare spazio.',
        'Ritira il Pokémon alla Pensione.', 'Annulla l’allenamento EV.',
        'Regole non disponibili.', 'Dati cambiati. Riprova.', 'Regole non riconosciute.',
        'Sfida', 'IV allenatori/selvatici', 'EV allenatori/selvatici',
        'Lotte della storia', 'Tutti con 31 IV e 0 EV.'),
    'EN': (
        'X  Rules', 'Rules', '→',
        'EVs and IVs', 'Max IVs', 'Trainer IVs', 'EV gains', 'Trainer EVs', 'TMs and HMs',
        'Default', 'Custom', 'Original', 'Normal', 'Starter', 'Catches',
        'Starter+Catches', '31', 'On', 'Off', '0',
        'Default / Custom / Challenge', '31 IVs in every stat.',
        'Opposing Trainers only.', 'You keep your current EVs.',
        'Opposing Trainers only.', 'Starter already chosen.', 'Future catches only.',
        'A  OK    B  Cancel', 'A  Open    B  Cancel', 'Confirm',
        'Each TM is used up.', 'Teach HM moves to use them',
        'in the field.', 'At 99, give one TM to a Pokémon.',
        'TMs are reusable.', 'Use HMs without teaching them.',
        'You need the HM and Badge.', 'To fly, choose Fly on HM02',
        'in the Bag.', 'At 99, give one TM to a Pokémon.',
        'Pick up the Pokémon at Day Care.', 'Cancel EV training.',
        'Rules unavailable.', 'Data changed. Try again.', 'Unknown rules data.',
        'Challenge', 'Trainer/Wild IVs', 'Trainer/Wild EVs',
        'In story battles, all Pokémon', 'have 31 IVs and 0 EVs.'),
    'FR': (
        'X  Règles', 'Règles', '→',
        'EV et IV', 'IV au max', 'IV Dresseurs', 'Gain d’EV', 'EV Dresseurs', 'CT et CS',
        'Par défaut', 'Perso', 'Original', 'Normaux', 'Starter', 'Captures',
        'Starter+Captures', '31', 'Oui', 'Non', '0',
        'Par défaut / Perso / Défi', '31 IV dans chaque stat.',
        'Dresseurs adverses uniquement.', 'Tu gardes les EV déjà gagnés.',
        'Dresseurs adverses uniquement.', 'Starter déjà choisi.', 'Prochaines captures seulement.',
        'A  OK    B  Annuler', 'A  Ouvrir    B  Annuler', 'Confirmer',
        'Chaque CT ne sert qu’une fois.', 'Pour utiliser une CS sur le',
        'terrain, enseigne sa capacité.', 'À 99, donne une CT à un Pokémon.',
        'CT réutilisables.', 'Inutile d’enseigner les CS.',
        'Il te faut la CS et le Badge.', 'Pour voler, choisis Vol',
        'sur la CS02 dans le Sac.', 'À 99, donne une CT à un Pokémon.',
        'Reprends le Pokémon à la Pension.', 'Annule l’entraînement EV.',
        'Règles indisponibles.', 'Données modifiées. Réessaie.', 'Règles non reconnues.',
        'Défi', 'IV Dresseurs/sauvages', 'EV Dresseurs/sauvages',
        'En combat dans l’histoire,', 'tous ont 31 IV et 0 EV.'),
    'ES': (
        'X  Reglas', 'Reglas', '→',
        'EV e IV', 'IV máximos', 'IV de Entrenadores', 'Ganar EV', 'EV de Entrenadores', 'MT y MO',
        'Por defecto', 'A medida', 'Original', 'Normales', 'Inicial', 'Capturas',
        'Inicial+Capturas', '31', 'Sí', 'No', '0',
        'Por defecto / A medida / Desafío', '31 IV en cada característica.',
        'Solo Entrenadores rivales.', 'Conservas los EV obtenidos.',
        'Solo Entrenadores rivales.', 'Inicial elegido.', 'Solo futuras capturas.',
        'A OK  B Cancelar', 'A  Abrir    B  Cancelar', 'Confirmar',
        'Cada MT se gasta al usarla.', 'Para usar una MO fuera del',
        'combate, enseña el movimiento.', 'Con 99, dale una MT a un Pokémon.',
        'Las MT no se gastan.', 'Usa las MO sin enseñarlas.',
        'Necesitas la MO y la medalla.', 'Para volar, elige Vuelo en',
        'la MO02 de la Mochila.', 'Con 99, dale una MT a un Pokémon.',
        'Recoge al Pokémon en la Guardería.', 'Cancela el entrenamiento de EV.',
        'Reglas no disponibles.', 'Han cambiado los datos.', 'Reglas desconocidas.',
        'Desafío', 'IV Entrenadores/salvajes', 'EV Entrenadores/salvajes',
        'Combates de la historia', 'Todos con 31 IV y 0 EV.'),
    'DE': (
        'X  Regeln', 'Regeln', '→',
        'FP und DV', 'Max. DV', 'Trainer-DV', 'FP-Gewinn', 'Trainer-FP', 'TM und VM',
        'Standard', 'Eigene', 'Original', 'Normal', 'Starter', 'Gefangene',
        'Starter+Fänge', '31', 'An', 'Aus', '0',
        'Standard / Eigene / Herausforderung', '31 DV auf jedem Wert.',
        'Nur gegnerische Trainer.', 'Bisherige FP bleiben erhalten.',
        'Nur gegnerische Trainer.', 'Starter bereits gewählt.', 'Nur für künftige Fänge.',
        'A  OK    B  Abbruch', 'A  Öffnen    B  Abbruch', 'Bestätigen',
        'Jede TM ist nur einmal nutzbar.', 'Für VM im Feld muss ein Pokémon',
        'die Attacke beherrschen.', 'Bei 99 gib einem Pokémon eine TM.',
        'TMs sind mehrfach nutzbar.', 'VMs ohne Erlernen einsetzen.',
        'Du brauchst VM und Orden.', 'Zum Fliegen wähle Fliegen',
        'bei VM02 im Beutel.', 'Bei 99 gib einem Pokémon eine TM.',
        'Hol das Pokémon aus der Pension.', 'Brich das FP-Training ab.',
        'Regeln nicht verfügbar.', 'Daten geändert. Erneut versuchen.', 'Regeln unbekannt.',
        'Herausforderung', 'DV Trainer/Wilde', 'FP Trainer/Wilde',
        'In Storykämpfen haben alle', 'Pokémon 31 DV und 0 FP.'),
}


def require(ok, why):
    if not ok:
        raise ValueError('New Game rules: ' + why)


def lines(lang):
    require(lang in LABELS, 'language')
    return LABELS[lang]


PAIRS = {3:(9,10,45),4:(12,13,14,15),5:(12,16),6:(17,18),7:(12,19),8:(11,10),
         46:(16,),47:(19,)}


def sheet_units(labels):
    """16-bit text units including terminators for the Settings edit page."""
    def units(*ids):
        return sum(len(labels[i])+1 for i in ids)
    def longest(row):
        return max(units(i) for i in PAIRS[row])
    heading=max(units(1,i) for i in range(20,27))
    fixed=units(3,4,5,6,7,27)
    # The locked starter hint only applies with Catches or Normal.
    locked=units(25,26)+max(units(12),units(14))
    common=fixed+max(locked,heading+longest(4))
    return dict(default=fixed+units(9,12,12,17,12)+max(heading,units(25,26)),
                custom=common+units(10)+longest(5)+longest(6)+longest(7),
                challenge=units(48,49,3,45,4,46,16,6,18,47,19,27)+max(units(14),units(15)),
                reusable=units(1,34,35,36,37,38,8,10,27),
                original=units(1,30,31,32,33,8,11,27))


def encode(labels, table, widths):
    require(len(labels)==50 and len(widths)==509, 'catalogue')
    result = bytearray(2*len(labels))
    seen, pixels = {}, []
    for i, line in enumerate(labels):
        codes = [table.get(c,0) for c in line]
        require(0<len(codes)<48 and all(256<g<=509 and 0<widths[g-1]<=16 for g in codes), 'glyph')
        width = sum(widths[g-1] for g in codes)
        limit = 14 if i==2 else 200 if i in (0,43,44) else 212
        require(width<=limit, f'width #{i}: {width} px')
        pixels.append(width)
        if line not in seen:
            seen[line] = len(result)
            result.extend(g-256 for g in codes)
            result.append(0)
        struct.pack_into('<H', result, 2*i, seen[line])
    require(len(result)<=TEXT_CAPACITY, f'text uses {len(result)} bytes')
    for row, ids in PAIRS.items():
        right=max(pixels[n] for n in ids)
        require(right<=96, f'Settings value #{row}: {right} px')
        require(pixels[row]+right<=184, f'label/value overlap #{row}')
    require(max(sheet_units(labels).values())<=176, 'Settings string pool')
    return bytes(result)


ENTRIES = ('game_rules_read','game_rules_main','rules_panel_step','rules_panel_draw','rules_text')
# Only install a build produced by the pinned compiler in this process.
LINKED = None
STACK_USAGE = None


def digest(data):
    return sha256(data).hexdigest()


def check_program(code, entries):
    require(0<len(code)<=SCRATCH-START, f'code uses {len(code)} bytes')
    require(set(entries)==set(ENTRIES) and len(set(entries.values()))==len(ENTRIES)
            and all(a&1 and START<a<START+len(code) for a in entries.values())
            and entries['game_rules_read']==START+1, 'controller ABI')
    require(LINKED==(digest(code),entries), 'changed after linking')


def assemble(work):
    from sgp131 import ui_compile
    global LINKED, STACK_USAGE
    LINKED = STACK_USAGE = None
    with tempfile.TemporaryDirectory(dir=work) as folder:
        tmp = Path(folder).resolve()
        compiler, _ = ui_compile._toolchain(tmp, successor=True)
        obj = tmp / 'rule_menu.o'
        source = Path(__file__).resolve().with_suffix('.c')
        ui_compile._run([compiler, *ui_compile.FLAGS, '-c', str(source), '-o', str(obj)],
                        tmp, {obj.name,'rule_menu.su'})
        loader = ui_compile.module(ui_compile.SOURCE / 'features/options/tools/carica_text.py', 'loader_rules')
        code, symbols = loader.load_text(obj.read_bytes(), START, ENTRIES)
        entries = {name:symbols[name] for name in ENTRIES}
        LINKED = digest(code), entries.copy()
        check_program(code,entries)
        STACK_USAGE = (tmp / 'rule_menu.su').read_text()
        return code, entries


def pack_text(image, lang, charmap):
    from ndspy.narc import NARC
    from sgp131 import ui_compile, guide_content
    require(digest(charmap.read_bytes())==guide_content.CHARMAP_SHA256,'charmap')
    codec = ui_compile.module(ui_compile.SOURCE / 'features/options/tools/codifica_testo.py','rules_codec')
    table, _ = codec.carica_charmap(charmap)
    widths = NARC(image.file(145)).files[0][0x7f50:]
    return encode(lines(lang), table, widths)
