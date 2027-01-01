"""One welcome message and a single help page per first-setup row."""
from hashlib import sha256
from pathlib import Path
import struct

from ndspy.narc import NARC

from sgp131 import guide_content, ui_compile
from sgp131.rules137.first.first_text import require


TEXT = 0x023D3800
TEXT_SIZE = 1536

# Index 0 is the confirmation label beside the A button. Indices 1..3 are
# centered on the welcome screen. Help starts at 4 + 4 * row, in editor order.
HELP = {
    'IT': (
        ('Conferma', 'Grazie per aver scelto',
         'Sacred Gold Plus.', 'Buona avventura.'),
        ('Plus alza i livelli dei Pokémon',
         'degli Allenatori e cambia alcune',
         'squadre. Puoi regolare di nuovo',
         'la difficoltà in Opzioni.'),
        ('Plus alza il livello dei Pokémon',
         'selvatici fino al 100, anche se',
         'la difficoltà è su Normale.'),
        ('Custom aggiunge quattro voci.',
         'In Sfida tutti hanno 31 IV e 0 EV',
         'nelle lotte della storia. Starter',
         'e catture mantengono i 31 IV.'),
        ('Dai 31 IV in ogni statistica allo',
         'starter prima di sceglierlo, alle',
         'prossime catture o a entrambi.',
         'I tuoi Pokémon conservano i loro IV.'),
        ('Scegli 31 per dare IV perfetti',
         'ai Pokémon degli Allenatori',
         'avversari della storia. Gli IV',
         'degli alleati restano invariati.'),
        ('Con No smetti di guadagnare EV',
         'e conservi quelli già ottenuti.',
         'Prima ritira i Pokémon iscritti',
         'ai corsi EV della Pensione.'),
        ('Con 0, i Pokémon degli Allenatori',
         'avversari della storia lottano',
         'senza EV. Gli EV degli alleati',
         'restano invariati.'),
        ('In Custom riusi le MT e puoi',
         'usare le MN senza insegnarle.',
         'Servono la MN e la medaglia.',
         'Per volare, usa la MN02 dalla Borsa.'),
        ('Con Sinistra e Destra prova le 20',
         'cornici per i dialoghi e le pagine',
         'della Guida.'),
        ('Prova i cinque colori di sfondo',
         'per Opzioni e Guida. Puoi cambiare',
         'la cornice separatamente.'),
        ('Con Sì i Pokémon si muovono',
         'tra una mossa e l’altra. Puoi',
         'regolare le animazioni delle mosse',
         'a parte, in Opzioni.'),
        ('Con Originale decide il gioco.',
         'Se scegli il profilo 2 o 3,',
         'il Dono Segreto usa il profilo 1.'),
    ),
    'EN': (
        ('Apply', 'Thanks for choosing',
         'Sacred Gold Plus.', 'Enjoy your adventure.'),
        ('Plus raises the levels of Trainers’',
         'Pokémon and changes some teams.',
         'You can change the difficulty',
         'later in Options.'),
        ('Plus raises wild Pokémon levels',
         'up to a maximum of Lv. 100, even',
         'if you set Difficulty to Normal.'),
        ('Custom adds four settings.',
         'In Challenge, all Pokémon have',
         '31 IVs and 0 EVs in story battles.',
         'Starters and catches keep 31 IVs.'),
        ('Set every IV to 31 for your',
         'starter before you choose it,',
         'future catches or both. Pokémon',
         'you already own keep their IVs.'),
        ('Choose 31 to give opposing',
         'Trainers’ Pokémon perfect IVs',
         'in story battles. Your partners’',
         'Pokémon keep their own IVs.'),
        ('Off stops new EV gains. You keep',
         'the EVs you already earned.',
         'Pick up any Pokémon in EV training',
         'at Day Care first.'),
        ('Choose 0 to give opposing',
         'Trainers’ Pokémon no EVs in story',
         'battles. Your party and your',
         'partners’ Pokémon keep their EVs.'),
        ('Custom lets you reuse TMs and',
         'use HMs without teaching moves.',
         'You still need the HM and Badge.',
         'To fly, use HM02 in the Bag.'),
        ('Press Left or Right to preview',
         '20 frames. Your choice appears',
         'around dialogue and Guide entries.'),
        ('Try five background colors for',
         'Options and the Guide. You can',
         'choose a frame separately.'),
        ('Turn this on to see Pokémon move',
         'between attacks. You can change',
         'move animations separately',
         'in Options.'),
        ('Original lets the game choose.',
         'If you pick profile 2 or 3,',
         'Mystery Gift uses profile 1.'),
    ),
    'FR': (
        ('Valider', 'Merci d’avoir choisi',
         'Sacred Gold Plus.', 'Bonne aventure.'),
        ('Plus augmente le niveau des',
         'Pokémon des Dresseurs et modifie',
         'certaines équipes. Tu peux changer',
         'la difficulté dans les Options.'),
        ('Plus augmente le niveau des Pokémon',
         'sauvages même en mode Normal.',
         'Le niveau maximal reste 100.'),
        ('Perso ajoute quatre réglages.',
         'En Défi, tous ont 31 IV et 0 EV',
         'en combat dans l’histoire. Starter',
         'et captures gardent les 31 IV.'),
        ('Donne 31 IV dans chaque stat',
         'à ton starter avant de le choisir',
         'ou aux prochaines captures. Tes',
         'Pokémon gardent leurs IV.'),
        ('Dans les combats de l’histoire,',
         'avec 31, les Pokémon des Dresseurs',
         'adverses ont des IV parfaits.',
         'Tes alliés gardent leurs IV.'),
        ('Avec Non, tu gardes tes EV et',
         'cesses d’en gagner. Reprends',
         'd’abord les Pokémon inscrits à un',
         'entraînement EV à la Pension.'),
        ('Dans les combats de l’histoire,',
         'avec 0, les Pokémon des Dresseurs',
         'adverses combattent sans EV.',
         'Tes alliés gardent leurs EV.'),
        ('En mode Perso, tu peux réutiliser',
         'les CT et utiliser les CS sans',
         'enseigner leurs capacités. Il te',
         'faut toujours la CS et le Badge.'),
        ('Avec Gauche et Droite, essaie les',
         '20 cadres pour les dialogues et',
         'les pages du Guide.'),
        ('Essaie cinq couleurs de fond pour',
         'les Options et le Guide. Tu peux',
         'choisir le cadre séparément.'),
        ('Avec Oui, les Pokémon bougent',
         'entre deux attaques. L’animation',
         'des capacités se règle à part.'),
        ('Avec Origine, le jeu choisit.',
         'Si tu choisis le profil 2 ou 3,',
         'le Cadeau Mystère utilise le 1.'),
    ),
    'ES': (
        ('Confirmar', 'Gracias por elegir',
         'Sacred Gold Plus.', 'Disfruta de la aventura.'),
        ('Plus sube el nivel de los Pokémon',
         'de los Entrenadores y cambia',
         'algunos equipos. Puedes cambiar',
         'la dificultad en Opciones.'),
        ('Plus sube el nivel de los Pokémon',
         'salvajes hasta un máximo de 100',
         'incluso en dificultad Normal.'),
        ('A medida añade cuatro ajustes.',
         'En los combates de la historia,',
         'Desafío da 31 IV y 0 EV a todos.',
         'Inicial y capturas conservan 31 IV.'),
        ('Da 31 IV en cada característica',
         'al inicial antes de elegirlo o a',
         'las próximas capturas. Los Pokémon',
         'que ya tienes conservan sus IV.'),
        ('Con 31, los Pokémon de los',
         'Entrenadores rivales de la historia',
         'tienen IV perfectos. Tus aliados',
         'conservan sus IV.'),
        ('Con No dejas de ganar EV y',
         'conservas los que ya tienes.',
         'Antes recoge a los Pokémon en',
         'cursos de EV de la Guardería.'),
        ('Con 0, los Pokémon de los',
         'Entrenadores rivales de la historia',
         'luchan sin EV. Tu equipo y tus',
         'aliados conservan sus EV.'),
        ('Con A medida reutilizas las MT y',
         'usas las MO sin enseñarlas.',
         'Necesitas la MO y la medalla.',
         'Usa Vuelo desde MO02 en la Mochila.'),
        ('Con Izquierda y Derecha prueba los',
         '20 marcos para los diálogos y las',
         'páginas de la Guía.'),
        ('Prueba cinco colores de fondo para',
         'Opciones y la Guía. Puedes cambiar',
         'el marco por separado.'),
        ('Con Sí, los Pokémon se mueven',
         'entre ataques. Puedes ajustar las',
         'animaciones de los movimientos',
         'por separado en Opciones.'),
        ('Con Original, el juego elige.',
         'Si eliges el perfil 2 o 3,',
         'el Regalo Misterioso usa el 1.'),
    ),
    'DE': (
        ('Bestätigen', 'Danke, dass du',
         'Sacred Gold Plus gewählt hast.', 'Viel Spaß auf deiner Reise.'),
        ('Plus erhöht das Level der Pokémon',
         'von Trainern und ändert einige',
         'Teams. Du kannst die Schwierigkeit',
         'später in den Optionen ändern.'),
        ('Plus erhöht das Level wilder',
         'Pokémon bis maximal Level 100.',
         'Das gilt auch auf Normal.'),
        ('Eigene zeigt vier Einstellungen.',
         'Bei der Herausforderung haben alle',
         'in Storykämpfen 31 DV und 0 FP.',
         'Starter und Fänge behalten 31 DV.'),
        ('Gib dem Starter vor der Wahl oder',
         'künftigen Fängen 31 DV auf jedem',
         'Wert. Deine bisherigen Pokémon',
         'behalten ihre DV.'),
        ('Mit 31 haben die Pokémon der',
         'gegnerischen Trainer in der Story',
         'perfekte DV. Die Pokémon deiner',
         'Partner behalten ihre DV.'),
        ('Mit Aus erhältst du keine neuen FP.',
         'Bisherige FP bleiben dir erhalten.',
         'Hol zuerst die Pokémon aus dem',
         'FP-Training in der Pension ab.'),
        ('Mit 0 kämpfen die Pokémon der',
         'gegnerischen Trainer in der Story',
         'ohne FP. Dein Team und deine',
         'Partner behalten ihre FP.'),
        ('Mit Eigene nutzt du TMs mehrmals',
         'und VMs ohne Erlernen. Du brauchst',
         'die VM und den Orden. Zum Fliegen',
         'wähle VM02 im Beutel.'),
        ('Probiere mit Links und Rechts die',
         '20 Rahmen für Dialoge und Seiten',
         'im Ratgeber aus.'),
        ('Probiere fünf Hintergrundfarben',
         'für Optionen und Ratgeber aus.',
         'Den Rahmen wählst du separat.'),
        ('Mit Ein bewegen sich Pokémon',
         'zwischen Attacken. Die Animationen',
         'der Attacken stellst du in den',
         'Optionen separat ein.'),
        ('Mit Original wählt das Spiel.',
         'Bei Profil 2 oder 3 nutzt das',
         'Geheimgeschehen Profil 1.'),
    ),
}


def lines(lang):
    require(lang in HELP, 'unsupported language')
    pages = HELP[lang]
    require(len(pages) == 13 and len(pages[0]) == 4 and
            all(3 <= len(page) <= 4 and all(page) for page in pages), 'help catalogue')
    return tuple(word for page in pages for word in page + ('',) * (4 - len(page)))


def encode(lang, table, widths):
    """52 little-endian offsets to byte glyphs. An unused fourth line points to a zero."""
    words = lines(lang)
    require(len(words) == 52 and len(widths) == 509, 'help catalogue')
    data = bytearray(2 * len(words))
    offsets = {}
    for i, word in enumerate(words):
        codes = [table.get(c, 0) for c in word]
        require(len(codes) < 48 and all(256 < g <= 509 and 0 < widths[g-1] <= 16 for g in codes),
                f'help glyphs or length at {i}')
        width = sum(widths[g-1] for g in codes)
        # Help starts two pixels inside a 200-pixel window.
        limit = 58 if i == 0 else 204 if i < 4 else 198
        require(width <= limit, f'{lang} help line {i} uses {width} px of {limit}')
        if word not in offsets:
            offsets[word] = len(data)
            data.extend(g - 256 for g in codes)
            data.append(0)
        struct.pack_into('<H', data, 2 * i, offsets[word])
    require(len(data) <= TEXT_SIZE, 'help text capacity')
    return bytes(data)


def pack_text(image, lang, charmap):
    charmap = Path(charmap)
    require(sha256(charmap.read_bytes()).hexdigest() == guide_content.CHARMAP_SHA256, 'charmap')
    codec = ui_compile.module(ui_compile.SOURCE / 'features/options/tools/codifica_testo.py',
                              'first_help_codec')
    table, _ = codec.carica_charmap(charmap)
    widths = NARC(image.file(145)).files[0][0x7f50:]
    return encode(lang, table, widths).ljust(TEXT_SIZE, b'\0')
