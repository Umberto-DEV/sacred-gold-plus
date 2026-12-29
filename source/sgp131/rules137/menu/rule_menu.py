"""Oak hook and one resident text bank for both rule editors."""
from hashlib import sha256
from pathlib import Path
import struct
import tempfile

START, TEXT, SCRATCH, END = 0x023CA600, 0x023CAD40, 0x023CB0CC, 0x023CB0E0
CALLBACK = 0x023D9F54
ROOT_SHA = '996283fa7aa5cb4f4ceb44880f11526249c72b785e88c59b7d71bccb8ca33107'
SAVE_SHA = '18afcc962732e36d21346f45cef705f6031584a83d3c921b4cfcc7fdd6702b1d'
SHINY_SHA = 'bc403b3dc69cc7d0f4ddb865ffb705560d9fe666cbf034b23f4c9b6af7b4be50'
OV36_SHA = '0592773d09be4bc664e3765d1add023eb6c4c641291ba7b3d53730cca68d8d0b'

# 0..2 entry, title and cursor; 3..8 rows; 9..19 options; 20..26 EV/IV help;
# 27..29 commands; 30..33 original, 34..39 custom; 40..44 refusals.
LABELS = {
    'IT': (
        'X  Regole', 'Regole', '→',
        'EV e IV', 'IV perfetti', 'IV allenatori', 'Guadagni EV', 'EV allenatori', 'MT e MN',
        'Predefinito', 'Custom', 'Originale', 'Normali', 'Starter', 'Catture',
        'Entrambi', 'Tutti a 31', 'Attivi', 'Disattivati', 'A zero',
        'Scegli Custom per modificare.', '31 IV in ogni statistica.',
        'Solo gli Allenatori avversari.', 'Conservi gli EV già ottenuti.',
        'Solo gli Allenatori avversari.', 'Starter già scelto.', 'Solo le prossime catture.',
        'A  OK    B  Annulla', 'A  Apri    B  Annulla', 'Conferma',
        'Ogni MT si consuma con l’uso.', 'Per usare le MN sul campo,',
        'insegnale a un Pokémon.', 'A 99, scegli DAI per fare spazio.',
        'Le MT non si consumano.', 'Usa le MN senza insegnarle.',
        'Servono MN e medaglia.', 'Per volare, scegli Vola',
        'sulla MN02 nella Borsa.', 'A 99, scegli DAI per fare spazio.',
        'Ritira il Pokémon alla Pensione.', 'Annulla l’allenamento EV.',
        'Regole non disponibili.', 'Dati cambiati. Riprova.', 'Regole non riconosciute.'),
    'EN': (
        'X  Rules', 'Rules', '→',
        'EVs and IVs', 'Perfect IVs', 'Trainer IVs', 'EV gains', 'Trainer EVs', 'TMs and HMs',
        'Default', 'Custom', 'Original', 'Normal', 'Starter', 'Catches',
        'Both', 'All 31', 'On', 'Off', 'Zero',
        'Choose Custom to edit.', '31 IVs in every stat.',
        'Opposing Trainers only.', 'You keep your current EVs.',
        'Opposing Trainers only.', 'Starter already chosen.', 'Future catches only.',
        'A  OK    B  Cancel', 'A  Open    B  Cancel', 'Confirm',
        'Each TM is used up.', 'Teach HM moves to use them',
        'in the field.', 'At 99, give one TM to a Pokémon.',
        'TMs are reusable.', 'Use HMs without teaching them.',
        'You need the HM and Badge.', 'To fly, choose Fly on HM02',
        'in the Bag.', 'At 99, give one TM to a Pokémon.',
        'Pick up the Pokémon at Day Care.', 'Cancel EV training.',
        'Rules unavailable.', 'Data changed. Try again.', 'Unknown rules data.'),
    'FR': (
        'X  Règles', 'Règles', '→',
        'EV et IV', 'IV parfaits', 'IV adverses', 'Gain d’EV', 'EV adverses', 'CT et CS',
        'Par défaut', 'Perso', 'Original', 'Normaux', 'Starter', 'Captures',
        'Les deux', 'Tous à 31', 'Activé', 'Désactivé', 'À zéro',
        'Choisis Perso pour modifier.', '31 IV dans chaque stat.',
        'Dresseurs adverses uniquement.', 'Tu gardes les EV déjà gagnés.',
        'Dresseurs adverses uniquement.', 'Starter déjà choisi.', 'Prochaines captures seulement.',
        'A  OK    B  Annuler', 'A  Ouvrir    B  Annuler', 'Confirmer',
        'Chaque CT ne sert qu’une fois.', 'Pour utiliser une CS sur le',
        'terrain, enseigne sa capacité.', 'À 99, donne une CT à un Pokémon.',
        'CT réutilisables.', 'Inutile d’enseigner les CS.',
        'Il te faut la CS et le Badge.', 'Pour voler, choisis Vol',
        'sur la CS02 dans le Sac.', 'À 99, donne une CT à un Pokémon.',
        'Reprends le Pokémon à la Pension.', 'Annule l’entraînement EV.',
        'Règles indisponibles.', 'Données modifiées. Réessaie.', 'Règles non reconnues.'),
    'ES': (
        'X  Reglas', 'Reglas', '→',
        'EV e IV', 'IV perfectos', 'IV rivales', 'Ganancia de EV', 'EV rivales', 'MT y MO',
        'Por defecto', 'A medida', 'Original', 'Normales', 'Inicial', 'Capturas',
        'Ambos', 'Todos a 31', 'Activa', 'Inactiva', 'A cero',
        'Elige A medida para editar.', '31 IV en cada característica.',
        'Solo Entrenadores rivales.', 'Conservas los EV obtenidos.',
        'Solo Entrenadores rivales.', 'Ya elegiste al inicial.', 'Solo las próximas capturas.',
        'A  OK    B  Cancelar', 'A  Abrir    B  Cancelar', 'Confirmar',
        'Cada MT se gasta al usarla.', 'Para usar una MO fuera del',
        'combate, enseña el movimiento.', 'Con 99, dale una MT a un Pokémon.',
        'Las MT no se gastan.', 'Usa las MO sin enseñarlas.',
        'Necesitas la MO y la medalla.', 'Para volar, elige Vuelo en',
        'la MO02 de la Mochila.', 'Con 99, dale una MT a un Pokémon.',
        'Recoge al Pokémon en la Guardería.', 'Cancela el entrenamiento de EV.',
        'Reglas no disponibles.', 'Han cambiado los datos.', 'Reglas desconocidas.'),
    'DE': (
        'X  Regeln', 'Regeln', '→',
        'FP und DV', 'Perfekte DV', 'Trainer-DV', 'FP-Gewinn', 'Trainer-FP', 'TM und VM',
        'Standard', 'Eigene', 'Original', 'Normal', 'Starter', 'Gefangene',
        'Beide', 'Alle 31', 'An', 'Aus', 'Auf null',
        'Wähle Eigene zum Bearbeiten.', '31 DV auf jedem Wert.',
        'Nur gegnerische Trainer.', 'Bisherige FP bleiben erhalten.',
        'Nur gegnerische Trainer.', 'Starter bereits gewählt.', 'Nur für künftige Fänge.',
        'A  OK    B  Abbruch', 'A  Öffnen    B  Abbruch', 'Bestätigen',
        'Jede TM ist nur einmal nutzbar.', 'Für VM im Feld muss ein Pokémon',
        'die Attacke beherrschen.', 'Bei 99 gib einem Pokémon eine TM.',
        'TMs sind mehrfach nutzbar.', 'VMs ohne Erlernen einsetzen.',
        'Du brauchst VM und Orden.', 'Zum Fliegen wähle Fliegen',
        'bei VM02 im Beutel.', 'Bei 99 gib einem Pokémon eine TM.',
        'Hol das Pokémon aus der Pension.', 'Brich das FP-Training ab.',
        'Regeln nicht verfügbar.', 'Daten geändert. Erneut versuchen.', 'Regeln unbekannt.'),
}


def require(ok, why):
    if not ok:
        raise ValueError('New Game rules: ' + why)


def lines(lang):
    require(lang in LABELS, 'language')
    return LABELS[lang]


def encode(labels, table, widths):
    require(len(labels)==45 and len(widths)==509, 'catalogue')
    result = bytearray(2*len(labels))
    seen, pixels = {}, []
    for i, line in enumerate(labels):
        codes = [table.get(c,0) for c in line]
        require(0<len(codes)<64 and all(256<g<=509 and 0<widths[g-1]<=16 for g in codes), 'glyph')
        width = sum(widths[g-1] for g in codes)
        limit = 14 if i==2 else 200 if i in (0,43,44) else 212
        require(width<=limit, f'width #{i}: {width} px')
        pixels.append(width)
        if line not in seen:
            seen[line] = len(result)
            result.extend(g-256 for g in codes)
            result.append(0)
        struct.pack_into('<H', result, 2*i, seen[line])
    for i, ids in enumerate(((9,10),(12,13,14,15),(12,16),(17,18),(12,19),(11,10))):
        require(pixels[3+i]+max(pixels[n] for n in ids)<=184, 'label/value overlap')
    require(len(result)<=SCRATCH-TEXT, f'text uses {len(result)} bytes')
    return bytes(result)


ENTRIES = ('game_rules_read','game_rules_main','rules_panel_step','rules_panel_draw','rules_text')
# Only install a build produced by the pinned compiler in this process.
LINKED = None
STACK_USAGE = None


def digest(data):
    return sha256(data).hexdigest()


def check_program(code, entries):
    require(0<len(code)<=TEXT-START, f'code uses {len(code)} bytes')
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


def plan(image, parts, bank):
    code, symbols = parts
    check_program(code,symbols)
    require(0<len(bank)<=SCRATCH-TEXT,'text area')
    require(image.arm(CALLBACK,4)==struct.pack('<I',0x023D9EA3),'New Game callback')
    require(digest(image.arm(0x023D9000,0xF60))==ROOT_SHA,'onboarding preimage')
    require(digest(image.arm(0x020272B0,60))==SAVE_SHA,'save array ABI')
    require(image.arm(START,END-START)==bytes(END-START),'occupied resident area')
    require(digest(image.arm(0x023C9100,8192))==SHINY_SHA,'shiny.native preimage')
    require(digest(image.overlay(36))==OV36_SHA,'New Game and Continue roots')
    return [(name,image.offset(address,len(data)),data) for name,address,data in (
        ('rule-menu-code',START,code), ('rule-menu-text',TEXT,bank),
        ('rule-menu-entry',CALLBACK,struct.pack('<I',symbols['game_rules_main'])))]


def edits(image, lang, parts, charmap):
    return plan(image,parts,pack_text(image,lang,charmap))
