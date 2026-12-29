"""Read exact candidate facts and render localized player reference PDFs.

Only codecs and layouts are public. Cartridge names, tables and Guide prose
remain in memory until the caller explicitly requests player documents.
"""
from __future__ import annotations
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import tempfile
import unicodedata
from xml.sax.saxutils import escape
from ndspy.narc import NARC
from ndspy.rom import NintendoDSRom
from distribution.release_series import R1, STAGED, VERSIONS, combined_layout, primary_sources, publication_counts
from localization.catalogue import load_strings, LOCALES
from localization.guide import evolution_description
from localization.messages import _TEXT
from translation.message_codec import Bank
from sgp131.guide_content import read_content

SOURCE = Path(__file__).resolve().parents[1]
MAP_HEADERS, MAP_COUNT = 0x020F6BE0, 540
LABELS = ('installation news events pokemon locations evolutions items trainers gameplay '
          'species number type stats ability level move before after map method parameter '
          'target item trainer party source page credits originals coverage same_data '
          'candidate_note event_note credits_note cheats_note language_selector none day '
          'night grass water old_rod good_rod super_rod morning minimum maximum '
          'new_game_fix new_languages encounter_note headbutt_note contest_note safari_note').split()
REQUIRED = ({f'd:news:{i}' for i in range(46)} | {f'd:install:{i}' for i in range(15)} |
            {'d:label:' + key for key in LABELS})
FILENAMES = ('Installation','Whats-New','Special-Events','Pokemon-Changes',
             'Pokemon-Locations','Evolutions','Items-TMs','Trainers','Game-Guide')
PLAYER_OVERRIDES = tuple(('install:' + str(i)) for i in (1,2,5,10,11,13)) + (
    'news:31','news:44','label:credits_note','label:originals',
    'label:language_selector','label:new_languages','label:updater_intro')
WALK_KEYS = ('apply_intro', 'backup', 'browser', 'browser_h', 'capture', 'choose', 'copy', 'download', 'extract', 'files', 'firstplay', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'h7', 'hash_warn', 'help', 'mac', 'mac_h', 'offline', 'offline_h', 'ref_a', 'ref_b', 'save_output', 'select', 'settings', 'sha_what', 'sha_where', 'stop', 'trouble', 'update_note', 'verify', 'windows', 'windows_h')
PLAYER_OVERRIDES += tuple('walk:'+key for key in WALK_KEYS)
PLAYER_REQUIRED = {'p:r2:' + key for key in PLAYER_OVERRIDES}
COMBINED_OVERRIDES = ('install:2', 'install:5', 'news:31', 'label:language_selector',
                      'label:updater_intro', 'walk:download', 'walk:choose', 'walk:sha_where')
COMBINED_REQUIRED = {'p:unified:' + key for key in COMBINED_OVERRIDES}
USA_OVERRIDES = {
    'install:2': {'plus'}, 'news:31': set(), 'label:language_selector': set(),
    'label:updater_intro': {'version', 'sources', 'plus'},
    'walk:download': {'version', 'routes'}, 'walk:sha_where': set(),
    'walk:choose': {'version'}, 'walk:stop': set(), 'walk:select': set(),
    'walk:offline': set(), 'walk:trouble': set(),
}
PLAYER_KEYS = PLAYER_REQUIRED | COMBINED_REQUIRED | {'p:usa:' + key for key in USA_OVERRIDES}
NAME_BANKS = dict(pokemon=237,item=222,move=750,map=279,ability=720,
                  type=735,trainer=729,**{'class':730},stat=443)
SELECTORS = dict(land=(0x0224768C,12),surf=(0x02247720,5),fish=(0x02247764,5),
                 rock=(0x0224779C,2),headbutt=(0x022477C0,6))


def _need(ok, reason):
    if not ok: raise ValueError(reason)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def validate_documents(values):
    """Refuse missing translations or unexpected formatter placeholders."""
    missing = REQUIRED - set(values)
    _need(not missing,'missing document translations: '+', '.join(sorted(missing)))
    _need(set(values)==REQUIRED and all(isinstance(v,str) and v.strip() for v in values.values()),
          'unexpected/empty document translation')
    for key,value in values.items():
        allowed = {'version'} if key=='d:install:0' else (
            {'version','language','target_sha256'} if key=='d:install:13' else set())
        _need(set(re.findall(r'\{([^{}]+)\}',value))==allowed,'document placeholder '+key)
    return values


def load_documents(locale):
    """Return the unchanged historical document copy, excluding r2 overlays."""
    values=load_strings(locale,'documents')
    return validate_documents({key:value for key,value in values.items()
                               if key not in PLAYER_KEYS})


def load_player_documents(locale, *, combined=False, version="1.3.2"):
    """Require all explicitly localized r2 overlays without altering old copy."""
    _need(version in VERSIONS, "unsupported player document version")
    values=load_strings(locale,'documents')
    words=validate_documents({key:value for key,value in values.items()
                              if key not in PLAYER_KEYS})
    overlays={key:value for key,value in values.items() if key in PLAYER_REQUIRED}
    _need(set(overlays)==PLAYER_REQUIRED and all(value.strip() for value in overlays.values()),
          'missing/empty player document translations')
    for key,value in overlays.items():
        allowed=({'version','language','target_name','target_bytes','target_sha256'}
                 if key=='p:r2:install:13' else ({'package_revision'} if key=='p:r2:walk:download' else set()))
        _need(set(re.findall(r'\{([^{}]+)\}',value))==allowed,'player document placeholder '+key)
        words['d:'+key.removeprefix('p:r2:')]=value
    if combined:
        overlays={key:value for key,value in values.items() if key in COMBINED_REQUIRED}
        _need(set(overlays)==COMBINED_REQUIRED and all(value.strip() for value in overlays.values()),
              'missing/empty unified player document translations')
        for key,value in overlays.items():
            _need(not re.findall(r'\{([^{}]+)\}',value),'unified document placeholder '+key)
            words['d:'+key.removeprefix('p:unified:')]=value
    if version in R1:
        _need(combined, f'{version} requires the combined player layout')
        # Derive only the new presentation; historical catalogue bytes and the
        # default 1.3.2 rendering remain unchanged.
        words = {key: value.replace('1.3.2', version) for key, value in words.items()}
        sources, routes = publication_counts(version)
        if version in STAGED:
            for key, fields in USA_OVERRIDES.items():
                value = values.get('p:usa:' + key, '')
                _need(value.strip() and set(re.findall(r'\{([^{}]+)\}', value)) == fields,
                      'missing or invalid USA document translation: ' + key)
                words['d:' + key] = value.format(version=version, sources=sources,
                                                plus=sources - 1, routes=routes)
        else:
            for key in ('d:install:2', 'd:label:updater_intro', 'd:walk:download'):
                words[key] = re.sub(r'\b175\b', str(routes), re.sub(r'\b35\b', str(sources), words[key]))
        before, after = {'EN': ('seven', 'eight'), 'IT': ('sette', 'otto'),
                         'FR': ('sept', 'huit'), 'ES': ('siete', 'ocho'),
                         'DE': ('sieben', 'acht')}[locale]
        for key in ('d:install:1', 'd:install:10', 'd:news:44',
                    'd:label:credits_note', 'd:label:new_languages'):
            words[key] = words[key].replace(before, after)
    if version == '1.3.4':
        market_fix = {
            'EN': 'Selecting an item to sell at a Poké Mart now opens the sale prompt.',
            'IT': 'Selezionando uno strumento da vendere al Pokémon-Market si apre la finestra di vendita.',
            'FR': 'Choisir un objet à vendre dans une Boutique Pokémon ouvre désormais la fenêtre de vente.',
            'ES': 'Al elegir un objeto para vender en una Tienda Pokémon, se abre la ventana de venta.',
            'DE': 'Wer im Pokémon-Markt einen Gegenstand zum Verkaufen auswählt, gelangt jetzt zum Verkaufsdialog.',
        }
        words['d:news:1'] += '\n\n' + market_fix[locale]
    if version in STAGED:
        words['d:news:0'] = words['d:news:0'].partition(' | ')[0]
        words.update({f'd:news:{i}': text.format(version=version) for i, text in _NEWS_135[locale].items()})
        if version == '1.3.6':
            words['d:news:1'] = _FIELD_136[locale]
        elif version == '1.3.7':
            intro, warning = _NEWS_137[locale]
            words['d:news:1'] = intro + '\n' + warning
            words['d:news:8'] = _OPTIONS_137[locale] + '\n' + WALK_SPEED_137[locale]
            words['d:news:15'] += '\n' + _TRAINING_137[locale]
            words['d:label:cheats_note'] = warning
            words['d:news:33'] = words['d:install:9']
            words['d:walk:firstplay'] += '\n' + warning
        # There is no separate per-version bug register for this successor.
        base = 'https://github.com/Umberto-DEV/sacred-gold-plus/blob/main/'
        words['d:news:42'] += f'\n{base}CHANGELOG.md\n{base}source/docs/known-bugs-hgss.md'
    return words


# Keep the original translations intact for reproducing older packages.
_NEWS_137 = {
    'EN': (
        'In 1.3.7, you can change two sets of rules independently in Options. Starting a new game? '
        'Press X after Professor Oak’s introduction. After editing, select Confirm in the Rules list, '
        'press A, then press A again on the main setup screen. B in the list discards your changes.\n'
        'Under EVs and IVs, Default keeps the usual rules. Choose Custom to set all six IVs to 31 for '
        'your starter before you receive it, for future regular catches, or for both. Other gifts, Eggs, '
        'trades and Pokémon you already own keep their IVs. You can turn off '
        'EV gains and keep your current EVs. For opposing story Trainers, you can select perfect IVs, '
        'zero EVs or both.\n'
        'Under TMs and HMs, Original uses up one TM when you teach a move. With Custom you keep the TM '
        'and can call a helper without teaching HM moves. You need the HM, the Badge and a valid location. '
        'Select HM02 in the Bag and choose Fly. Before switching back to Original, check that your party '
        'knows the moves you need for the return trip. If you get stuck, switch back to Custom.\n'
        'If you have 99 copies of TM07 in Mahogany Town, give one to a Pokémon to hold, then talk to Pryce again.\n'
        'Did you save on Route 47 just below Mira before fighting the two Team Rocket Grunts? '
        'If they’re still there after updating, take one step right, then one left.\n'
        'To choose a wild Pokémon’s nature, read Cheats/README.txt and enable just one of the 25 optional nature codes '
        'before the encounter. Leave shiny, gender and PID codes off.',
        'Check the full SHA-256 of your ROM before using cheats. In melonDS Android, a global XML import replaces '
        'all imported catalogs and turns off their cheats, including those for other games.'),
    'IT': (
        'Nella 1.3.7 puoi modificare separatamente le due regole in Opzioni. Se inizi una partita, '
        'premi X dopo l’introduzione del Prof. Oak. Dopo le modifiche, scegli Conferma nell’elenco '
        'Regole, premi A e poi di nuovo A nella schermata iniziale delle impostazioni. Con B '
        'nell’elenco annulli tutte le modifiche alle regole.\n'
        'In EV e IV, Predefinito mantiene le regole abituali. Con Custom puoi impostare tutti e sei '
        'gli IV a 31. Scegli Starter prima di riceverlo, Catture per le prossime catture ordinarie '
        'o Entrambi per attivare tutte e due le opzioni. Gli IV dei Pokémon che hai già, degli altri '
        'regali, delle Uova e dei Pokémon ricevuti in scambio restano invariati. '
        'Puoi bloccare i guadagni di EV senza perdere quelli già ottenuti. Per gli Allenatori avversari '
        'della storia puoi scegliere IV perfetti, EV a zero o entrambe le opzioni.\n'
        'In MT e MN, Originale consuma una MT quando insegni la mossa. Con Custom la MT resta nella Borsa '
        'e puoi chiamare un aiutante senza insegnare le mosse delle MN. Servono la MN, la medaglia e un '
        'luogo adatto. Seleziona la MN02 nella Borsa e scegli Vola. Prima di tornare a Originale, '
        'controlla che la squadra conosca le mosse necessarie per il rientro. Se resti bloccato, '
        'riattiva Custom.\n'
        'A Mogania, se hai 99 copie di MT07, scegli DAI per affidarne una a un Pokémon. Poi riparla con Alfredo.\n'
        'Hai salvato sul Percorso 47 subito sotto Matilde prima della lotta con le due Reclute Rocket? '
        'Se dopo l’aggiornamento sono ancora lì, fai un passo a destra e uno a sinistra.\n'
        'Per scegliere tra le 25 nature dei Pokémon selvatici, leggi Cheats/README.txt e attiva un solo codice facoltativo '
        'prima dell’incontro. Lascia disattivati i trucchi per cromatici, sesso e PID.',
        'Prima di usare i trucchi controlla lo SHA-256 completo della ROM. In melonDS Android l’importazione globale '
        'di un file XML sostituisce tutti i cataloghi importati e ne disattiva i trucchi, anche per gli altri giochi.'),
    'FR': (
        'Dans la version 1.3.7, vous pouvez modifier deux règles séparément dans les Options. En début de partie, '
        'appuyez sur X après la présentation du Prof. Chen. Une fois vos réglages terminés, choisissez '
        'Confirmer dans la liste des règles, appuyez sur A, puis de nouveau sur A à l’écran initial '
        'des réglages. Dans la liste, B annule toutes vos modifications.\n'
        'Dans EV et IV, le mode Par défaut conserve les règles habituelles. Le mode Perso permet de '
        'fixer les six IV à 31 pour le starter avant de le recevoir, pour les prochaines captures '
        'ordinaires ou pour les deux. Les autres Pokémon offerts, les Œufs, les Pokémon reçus par '
        'échange et ceux que vous possédez déjà gardent leurs IV. Vous pouvez bloquer les gains d’EV '
        'sans perdre les EV acquis. '
        'Pour les Dresseurs adverses du scénario, vous pouvez choisir des IV parfaits, des EV à zéro '
        'ou les deux.\n'
        'Dans CT et CS, le mode Original consomme une CT quand vous enseignez une capacité. En mode '
        'Perso, vous gardez la CT et pouvez faire appel à un Pokémon sans enseigner les capacités des '
        'CS. Il faut la CS, le Badge et un lieu adapté. Dans le Sac, sélectionnez la CS02 et choisissez '
        'Vol. Avant de repasser en mode Original, vérifiez que votre équipe connaît les capacités '
        'nécessaires pour revenir sur vos pas. En cas de blocage, réactivez le mode Perso.\n'
        'À Acajou, si vous avez 99 exemplaires de la CT07, donnez-en un à un Pokémon, puis reparlez à Frédo.\n'
        'Vous avez sauvegardé sur la Route 47 juste sous Mira avant le combat contre les deux Sbires Rocket ? '
        'S’ils sont encore là après la mise à jour, faites un pas à droite, puis un à gauche.\n'
        'Pour choisir parmi les 25 natures des Pokémon sauvages, lisez Cheats/README.txt et activez un seul code '
        'facultatif avant la rencontre. Laissez les codes de Pokémon chromatiques, de sexe et de PID désactivés.',
        'Vérifiez le SHA-256 complet de la ROM avant d’utiliser des codes. Dans melonDS Android, un import global '
        'au format XML remplace tous les catalogues importés et désactive leurs codes, y compris ceux des autres jeux.'),
    'ES': (
        'En la versión 1.3.7 puedes cambiar dos reglas por separado en Opciones. Si empiezas una '
        'partida, pulsa X tras la presentación del Prof. Oak. Cuando termines, elige Confirmar en la '
        'lista de reglas, pulsa A y vuelve a pulsar A en la pantalla inicial de ajustes. Si pulsas B '
        'en la lista, se descartan todos los cambios.\n'
        'En EV e IV, Por defecto mantiene las reglas habituales. Con el modo A medida puedes fijar los '
        'seis IV en 31 para tu Pokémon inicial antes de recibirlo, para las próximas capturas normales '
        'o para ambos. Los demás Pokémon de regalo, los Huevos, los Pokémon recibidos en intercambios '
        'y los que ya tienes conservan sus IV. Puedes dejar de ganar EV sin perder los que ya tienes. '
        'Para los Entrenadores '
        'rivales de la historia puedes elegir IV perfectos, EV a cero o ambas opciones.\n'
        'En MT y MO, Original gasta una MT al enseñar el movimiento. Con el modo A medida conservas la MT '
        'y puedes pedir ayuda a un Pokémon sin enseñar los movimientos de las MO. Necesitas la MO, la '
        'medalla y un lugar adecuado. En la Mochila, selecciona la MO02 y elige Vuelo. Antes de volver '
        'al modo Original, comprueba que tu equipo conoce los movimientos necesarios para regresar. '
        'Si no puedes volver, activa de nuevo el modo A medida.\n'
        'En Pueblo Caoba, si tienes 99 copias de la MT07, dale una a un Pokémon y vuelve a hablar con Fredo.\n'
        '¿Guardaste en la Ruta 47 justo debajo de Maiza antes de luchar contra los dos Reclutas del Team Rocket? '
        'Si siguen ahí tras actualizar, da un paso a la derecha y otro a la izquierda.\n'
        'Para elegir entre las 25 naturalezas de los Pokémon salvajes, lee Cheats/README.txt y activa un solo código '
        'opcional antes del encuentro. Deja desactivados los trucos de Pokémon variocolor, sexo y PID.',
        'Comprueba el SHA-256 completo de la ROM antes de usar trucos. En melonDS Android, la importación global '
        'de un archivo XML sustituye todos los catálogos importados y desactiva sus trucos, incluidos los de otros juegos.'),
    'DE': (
        'In Version 1.3.7 kannst du in den Optionen zwei Regeln unabhängig voneinander ändern. Drücke '
        'bei einem neuen Spiel nach Prof. Eichs Einführung X. Wähle nach dem Bearbeiten in der '
        'Regelliste „Bestätigen“ und drücke A. Drücke auf der ersten Einstellungsseite erneut A. '
        'Mit B verwirfst du in der Liste alle Änderungen.\n'
        'Bei „FP und DV“ gelten mit „Standard“ die gewohnten Regeln. Mit „Eigene“ kannst du alle sechs '
        'DV auf 31 setzen. Das gilt wahlweise für deinen Starter, für künftige reguläre Fänge oder für '
        'beides. Stell die Regel für den Starter ein, bevor du ihn erhältst. Andere Geschenke, Eier, '
        'ertauschte Pokémon und Pokémon, die du schon hast, behalten ihre DV. Schaltest du den '
        'FP-Gewinn aus, bleiben bisherige FP erhalten. '
        'Für gegnerische Trainer im Spielverlauf kannst du perfekte DV, null FP oder beides wählen.\n'
        'Bei „TM und VM“ verbrauchst du mit „Original“ eine TM, wenn du einem Pokémon eine Attacke '
        'beibringst. Mit „Eigene“ behältst du die TM. Du kannst ein Pokémon zu Hilfe rufen, auch wenn '
        'kein Teammitglied die VM-Attacke beherrscht. Du brauchst die VM, den Orden und einen passenden '
        'Ort. Wähle im Beutel bei VM02 '
        '„Fliegen“. Prüfe vor dem Wechsel zu „Original“, ob dein Team die Attacken für den Rückweg '
        'beherrscht. Kommst du nicht mehr zurück, wähle wieder „Eigene“.\n'
        'Wenn du in Mahagonia City schon 99 Exemplare der TM07 hast, gib einem Pokémon eine davon zum Tragen '
        'und sprich erneut mit Norbert.\n'
        'Hast du auf Route 47 direkt unter Orisa vor dem Kampf gegen die beiden Rocket-Rüpel gespeichert? '
        'Sind sie nach dem Update noch da, geh einen Schritt nach rechts und einen nach links.\n'
        'Für wilde Pokémon gibt es 25 optionale Codes, einen pro Wesen. Lies Cheats/README.txt und aktiviere vor '
        'der Begegnung nur einen davon. Lass Codes für Schillernde Pokémon, Geschlecht und PID ausgeschaltet.',
        'Prüfe vor dem Einsatz von Cheats den vollständigen SHA-256-Wert der ROM. In melonDS Android ersetzt der '
        'globale XML-Import alle importierten Kataloge und deaktiviert deren Cheats, auch für andere Spiele.'),
}


_OPTIONS_137 = {
    'EN': (
        'In Options, press Y for help or A to open a setting. Use Up or Down to select a row and '
        'Left or Right to change it. Press A to confirm or B to cancel. Back in the list, press X, '
        'then Left to select Apply. Press A. Save your game to keep your rule changes.'),
    'IT': (
        'In Opzioni, Y mostra la guida e A apre la voce. Scegli la riga con Su o Giù e cambia il '
        'valore con Sinistra o Destra. A conferma, B annulla. Torna alla lista, premi X e poi '
        'Sinistra per scegliere Applica. Premi A. Salva la partita per conservare le regole scelte.'),
    'FR': (
        'Dans les Options, Y affiche l’aide et A ouvre le réglage. Choisissez une ligne avec Haut '
        'ou Bas et modifiez-la avec Gauche ou Droite. A valide, B annule. De retour dans la liste, '
        'appuyez sur X, puis sur Gauche pour choisir Appliquer. Validez avec A. Sauvegardez votre '
        'partie pour conserver les règles choisies.'),
    'ES': (
        'En Opciones, pulsa Y para ver la ayuda o A para abrir un ajuste. Elige la fila con Arriba '
        'o Abajo y cambia el valor con Izquierda o Derecha. A confirma y B cancela. De vuelta en la '
        'lista, pulsa X y luego Izquierda para elegir Aplicar. Pulsa A. Guarda la partida para '
        'conservar las reglas elegidas.'),
    'DE': (
        'In den Optionen öffnet Y die Hilfe und A die Einstellung. Wähle mit Oben oder Unten eine '
        'Zeile und ändere den Wert mit Links oder Rechts. Mit A bestätigst du, mit B brichst du ab. '
        'Drücke in der Liste X und dann Links, um „Übernehmen“ auszuwählen. Bestätige mit A und '
        'speichere das Spiel, damit die Regeln erhalten bleiben.'),
}


WALK_SPEED_137 = {
    'EN': (
        'Walk speed is below TMs and HMs. It resets to Normal each session. After a few steps in '
        'a straight line, you walk or run at double speed while holding R (Hold R) or even without '
        'R (Fast). After going through a door or closing a menu, release the D-pad and press again. '
        'Battles, cycling, Surf, dialogue and music stay at normal speed.'),
    'IT': (
        'Trovi Andatura sotto MT e MN. A ogni avvio torna su Normale. Dopo i primi passi in linea '
        'retta, cammini o corri al doppio della velocità tenendo premuto R (Tieni R) o anche senza '
        'R (Rapida). Dopo una porta o un menu, rilascia la direzione e premila di nuovo. La velocità '
        'di lotte, bici, Surf, dialoghi e musica resta invariata.'),
    'FR': (
        'Sous CT et CS, Vitesse revient sur Normale à chaque démarrage. Après quelques pas en ligne '
        'droite, vous marchez ou courez deux fois plus vite en maintenant R (Maintenir R) ou même '
        'sans appuyer sur R (Rapide). Après une porte ou un menu, relâchez la croix directionnelle '
        'puis appuyez à nouveau. Combats, vélo, Surf, dialogues et musique gardent leur rythme habituel.'),
    'ES': (
        'Velocidad está debajo de MT y MO y vuelve a Normal al iniciar el juego. Tras unos pasos en '
        'línea recta, caminas o corres al doble de velocidad con R pulsado (Mantén R) o incluso sin '
        'pulsarlo (Rápida). Al cruzar una puerta o cerrar un menú, suelta la cruceta y vuelve a pulsar '
        'la dirección. Los combates, la bici, Surf, los diálogos y la música mantienen su ritmo habitual.'),
    'DE': (
        'Unter „TM und VM“ findest du „Lauftempo“. Bei jedem Start gilt „Normal“. Nach ein paar '
        'Schritten geradeaus gehst oder rennst du doppelt so schnell. Bei „R halten“ gilt das nur '
        'mit gedrückter R-Taste, bei „Schnell“ auch ohne R. Lass nach einer Tür oder einem Menü '
        'das Steuerkreuz kurz los und drücke es erneut. Kämpfe, Radfahren, Surfer, Dialoge und Musik '
        'behalten ihr normales Tempo.'),
}


_TRAINING_137 = {
    'EN': (
        'Before turning off EV gains, pick up any Pokémon enrolled in an EV course, even if the course '
        'has finished. Cancel any pending request to raise EVs. You can still lower EVs and continue '
        'level-only courses.'),
    'IT': (
        'Prima di disattivare i guadagni di EV, ritira i Pokémon iscritti a un corso EV, anche se il '
        'corso è finito. Annulla eventuali richieste di aumento degli EV in attesa di conferma. Puoi '
        'ancora ridurre gli EV e proseguire i corsi che aumentano solo il livello.'),
    'FR': (
        'Avant de désactiver les gains d’EV, reprenez les Pokémon inscrits à un entraînement aux EV, '
        'même terminé. Annulez toute demande d’augmentation d’EV en attente. Vous pouvez toujours '
        'réduire les EV et poursuivre les cours qui ne font gagner que des niveaux.'),
    'ES': (
        'Antes de desactivar la ganancia de EV, recoge a los Pokémon inscritos en un curso de EV, '
        'aunque ya haya terminado. Cancela cualquier aumento de EV pendiente de confirmación. Puedes '
        'seguir reduciendo los EV y continuar los cursos que solo sirven para subir de nivel.'),
    'DE': (
        'Hol alle Pokémon aus dem FP-Kurs ab, bevor du den FP-Gewinn ausschaltest. Das gilt auch '
        'nach Kursende. Brich ausstehende FP-Erhöhungen ab. Du kannst FP weiterhin senken. Kurse, '
        'die nur das Level erhöhen, laufen weiter.'),
}


_FIELD_136 = {
    'EN': 'In 1.3.6, the game loads the road ahead sooner as you ride north from Route 34 into Goldenrod City. When the Pokémon following you uses Surf, it can move around you if there’s room. Your save and settings carry over.',
    'IT': 'Nella 1.3.6, pedalando dal Percorso 34 verso Fiordoropoli, vedrai comparire prima il tratto di strada davanti a te. Se il Pokémon che ti segue usa Surf, ti gira intorno quando c’è spazio. Mantieni il salvataggio e le impostazioni.',
    'FR': 'Dans la version 1.3.6, la route se dessine plus tôt devant vous quand vous remontez la Route 34 à vélo vers Doublonville. Si le Pokémon qui vous suit utilise Surf, il vous contourne quand il a la place. Vous gardez votre sauvegarde et vos réglages.',
    'ES': 'En la versión 1.3.6, el camino aparece antes al ir en bici hacia el norte por la Ruta 34 en dirección a Ciudad Trigal. Si el Pokémon que te sigue usa Surf y tiene espacio, te rodea para llegar al agua. Conservas tu partida y tus ajustes.',
    'DE': 'In Version 1.3.6 wird der Weg vor dir früher geladen, wenn du auf Route 34 nach Norden auf Dukatia City zufährst. Setzt dein Begleit-Pokémon Surfer ein, geht es bei genügend Platz um dich herum. Spielstand und Einstellungen bleiben erhalten.',
}


_NEWS_135 = {
    'EN': {
        1: 'In {version}, the Bag, Options and Guide respond sooner. The crossing between Goldenrod City and Route 34 is smoother. Look for sea foam on the beach west of Cherrygrove City’s Pokémon Center. Your save and settings carry over.',
        3: 'In Options, L/R jumps between Game, Plus and Shiny. Set Trainer difficulty and wild level scaling separately. Both cap at Lv. 100.',
        7: 'Open the Guide from the field menu to browse 467 entries. A opens a link, B takes you back and L/R skips five entries.',
        8: 'In Options, use Left/Right to change a setting. Y shows help, X prompts you to apply changes and B lets you discard them.',
        9: 'Tap a direction to move one row. Hold it to scroll. Choose a DS Wi-Fi profile in Options. If you select 2 or 3, Mystery Gift uses profile 1. If a requested profile is missing, the game uses the first one set up. Leave the default to let the game choose.',
        10: 'On the Pokémon summary, L shows EVs, R shows IVs and SELECT returns to stats.',
        12: 'At the Violet and Blackthorn Poké Marts, a Silver Cap sets one IV to any value from 0 to 31. A Gold Cap sets all six to 31. Offspring can inherit the new IVs, which can also change Hidden Power. You only spend a Cap if an IV changes.',
        15: 'At the Route 34 Day Care, each EV costs 100. Reducing or resetting EVs is free. Classic allows 252 per stat and 510 total. Unlimited allows 252 in every stat. Before switching back, lower any EVs or training goals over the cap.',
        18: 'Classic gives 1/512 shiny odds. In Pro, your target starts at 1/4096. After chains of 10, 20 and 40, the next encounter uses 1/2048, 1/1024 and 1/512 respectively. Difficulty has no effect.',
        23: 'In the field, open your party and press R to access your PC Boxes. If the shortcut is unavailable, use the PC at a Pokémon Center.',
        28: 'Plus raises Trainer levels, changes some teams and replaces nine moves across seven Trainers. Normal keeps their original teams. In Trainer battles, a Poké Ball marks species you’ve caught.',
        42: 'See the changelog for fixes and test results. Known issues are listed separately.',
    },
    'IT': {
        1: 'Con la {version} Borsa, Opzioni e Guida rispondono prima. Il passaggio tra Fiordoropoli e il Percorso 34 è più fluido. Guarda la schiuma delle onde sulla spiaggia a ovest del Centro Pokémon di Fiorpescopoli. Mantieni salvataggio e impostazioni.',
        3: 'In Opzioni, usa L/R per passare tra Gioco, Plus e Cromatici. Puoi regolare separatamente la difficoltà degli Allenatori e il livello dei Pokémon selvatici. Il limite resta 100.',
        7: 'Apri la Guida dal menu di gioco per consultare le 467 voci. Con A apri un collegamento, con B torni indietro e con L/R salti cinque voci.',
        8: 'In Opzioni, cambia i valori con Sinistra/Destra. Y mostra la guida, X chiede conferma e B permette di scartare le modifiche.',
        9: 'Premi una volta per spostarti di una riga. Tieni premuto per scorrere. In Opzioni scegli un profilo Wi-Fi del DS. Se scegli il 2 o il 3, il Dono Segreto usa il profilo 1. Se il profilo richiesto manca, il gioco usa il primo configurato. Con Originale lasci la scelta al gioco.',
        10: 'Nel riepilogo del Pokémon, L mostra gli EV, R gli IV e SELECT le statistiche.',
        12: 'Nei Pokémon Market di Violapoli ed Ebanopoli, con un Tappo d’Argento imposti un IV da 0 a 31. Quello d’Oro porta tutti e sei a 31. Gli IV si ereditano e possono cambiare Introforza. Consumi il Tappo solo se cambia almeno un IV.',
        15: 'Alla Pensione del Percorso 34 ogni EV costa 100. Ridurre o azzerare gli EV è gratis. Classico consente 252 EV per statistica e 510 in tutto. Con Illimitato puoi dare 252 EV a tutte e sei. Per tornare a Classico, riduci gli EV e gli obiettivi dei corsi oltre il limite.',
        18: 'In Classico la probabilità di trovare un cromatico è 1/512. In Pro la specie scelta parte da 1/4096. Dopo 10, 20 e 40 incontri in catena sale a 1/2048, 1/1024 e 1/512 a partire dall’incontro successivo. La difficoltà non influisce.',
        23: 'Apri il menu Squadra e premi R per accedere ai Box. Se la scorciatoia è bloccata, usa il PC di un Centro Pokémon.',
        28: 'Con Plus salgono i livelli dei Pokémon degli Allenatori. Cambiano anche alcune squadre e nove mosse di sette Allenatori. In Normale le squadre restano le stesse. Anche nelle lotte con gli Allenatori, una Poké Ball indica le specie già catturate.',
        42: 'Nel registro delle modifiche trovi le correzioni e i risultati delle prove. I problemi noti sono elencati a parte.',
    },
    'FR': {
        1: 'Dans la version {version}, le Sac, les Options et le Guide répondent plus vite. Le passage entre Doublonville et la Route 34 est plus fluide. Observez l’écume sur la plage à l’ouest du Centre Pokémon de Ville Griotte. Vous gardez votre sauvegarde et vos réglages.',
        3: 'Dans les Options, L/R passe de Jeu à Plus ou Chromatique. Réglez séparément la difficulté des Dresseurs et le niveau des Pokémon sauvages. Le niveau maximal reste 100.',
        7: 'Le Guide du menu de jeu compte 467 entrées. A ouvre un lien, B revient à la page précédente et L/R saute cinq entrées.',
        8: 'Dans les Options, modifiez les valeurs avec Gauche/Droite. Y affiche l’aide, X demande confirmation et B permet d’annuler les modifications.',
        9: 'Appuyez une fois pour avancer d’une ligne. Maintenez la touche pour faire défiler la liste. Les Options permettent de choisir un profil Wi-Fi de la DS. Si vous choisissez le 2 ou le 3, le Cadeau Mystère utilise le profil 1. Si le profil demandé manque, le jeu utilise le premier profil configuré. Par défaut, le jeu choisit lui-même.',
        10: 'Dans le résumé du Pokémon, L affiche les EV, R les IV et SELECT les statistiques.',
        12: 'Dans les Boutiques Pokémon de Mauville et d’Ébènelle, une Capsule d’Argent règle un IV entre 0 et 31. Une Capsule d’Or porte les six à 31. Les nouveaux IV peuvent se transmettre aux petits et modifier Puissance Cachée. Vous ne dépensez la Capsule que si un IV change.',
        15: 'À la Pension de la Route 34, chaque EV coûte 100. La réduction et la remise à zéro sont gratuites. Le mode Classique autorise 252 EV par statistique et 510 au total. Sans limite permet 252 EV dans chaque statistique. Pour revenir en Classique, réduisez les EV et les objectifs qui dépassent le plafond.',
        18: 'En mode Classique, les chances de trouver un chromatique sont de 1/512. En Pro, elles passent de 1/4096 à 1/2048, 1/1024 puis 1/512 pour la cible dès la rencontre qui suit une chaîne de 10, 20 puis 40. La difficulté ne change rien.',
        23: 'Ouvrez le menu de votre équipe et appuyez sur R pour accéder aux Boîtes. Si le raccourci est indisponible, utilisez le PC d’un Centre Pokémon.',
        28: 'En Plus, les Pokémon des Dresseurs gagnent des niveaux. Certaines équipes changent, ainsi que neuf capacités chez sept Dresseurs. En Normal, leurs équipes restent les mêmes. En combat contre un Dresseur, une Poké Ball indique les espèces déjà capturées.',
        42: 'Le journal des modifications détaille les correctifs et les tests. Les problèmes connus sont répertoriés à part.',
    },
    'ES': {
        1: 'En la versión {version}, la Bolsa, las Opciones y la Guía responden antes. El paso entre Ciudad Trigal y la Ruta 34 es más fluido. Fíjate en la espuma de las olas en la playa al oeste del Centro Pokémon de Ciudad Cerezo. Conservas tu partida y tus ajustes.',
        3: 'En Opciones, usa L/R para pasar de Juego a Plus o Variocolor. Ajusta por separado la dificultad de los Entrenadores y el nivel de los Pokémon salvajes. El nivel máximo sigue en 100.',
        7: 'Abre la Guía desde el menú del juego para consultar sus 467 entradas. A abre un enlace, B vuelve atrás y L/R salta cinco entradas.',
        8: 'En Opciones, cambia los valores con Izquierda/Derecha. Y muestra la ayuda, X pide confirmación y B permite descartar los cambios.',
        9: 'Pulsa una vez para avanzar una fila. Mantén pulsado para recorrer la lista. En Opciones puedes elegir un perfil Wi-Fi de la DS. Si eliges el 2 o el 3, el Regalo Misterioso usa el perfil 1. Si falta el perfil solicitado, se usa el primero que esté configurado. Con el ajuste predeterminado, el juego elige el perfil.',
        10: 'En los datos del Pokémon, L muestra los EV, R los IV y SELECT las características.',
        12: 'En las Tiendas Pokémon de Ciudad Malva y Ciudad Endrino, una Chapa Plateada fija un IV entre 0 y 31. Una Dorada sube los seis a 31. Las crías pueden heredar los nuevos IV, que también pueden cambiar Poder Oculto. Solo gastas la Chapa si cambia algún IV.',
        15: 'En la Guardería de la Ruta 34, cada EV cuesta 100. Reducirlos o reiniciarlos es gratis. Clásico permite 252 EV por característica y 510 en total. Sin límite permite 252 en cada una. Para volver a Clásico, baja los EV y los objetivos que superen el límite.',
        18: 'En Clásico, la probabilidad de encontrar un variocolor es de 1/512. En Pro, la especie elegida parte de 1/4096. Tras cadenas de 10, 20 y 40, sube a 1/2048, 1/1024 y 1/512 desde el siguiente encuentro. La dificultad no influye.',
        23: 'Abre el menú del equipo y pulsa R para acceder a las Cajas. Si el atajo no está disponible, usa el PC de un Centro Pokémon.',
        28: 'En Plus sube el nivel de los Pokémon de los Entrenadores. Cambian algunos equipos y nueve movimientos de siete Entrenadores. En Normal conservan sus equipos originales. En combates contra Entrenadores, una Poké Ball marca las especies que ya has capturado.',
        42: 'Consulta el registro de cambios para ver las correcciones y las pruebas. Los problemas conocidos figuran en una lista aparte.',
    },
    'DE': {
        1: 'Ab Version {version} reagieren Beutel, Optionen und Ratgeber schneller. Der Übergang zwischen Dukatia City und Route 34 läuft flüssiger. Am Strand westlich des Pokémon-Centers von Rosalia City siehst du die Gischt. Spielstand und Einstellungen bleiben erhalten.',
        3: 'Wechsle in den Optionen mit L/R zwischen Spiel, Plus und Shiny. Die Schwierigkeit der Trainer und das Level wilder Pokémon stellst du getrennt ein. Das Höchstlevel bleibt 100.',
        7: 'Der Ratgeber im Spielmenü enthält 467 Einträge. A öffnet einen Link, B führt zurück und L/R springt fünf Einträge weiter.',
        8: 'Ändere die Werte in den Optionen mit Links/Rechts. Y zeigt die Hilfe, X fragt nach einer Bestätigung und mit B kannst du Änderungen verwerfen.',
        9: 'Drücke kurz für eine Zeile oder halte die Richtung zum Scrollen gedrückt. In den Optionen wählst du ein Wi-Fi-Profil des DS. Wählst du 2 oder 3, nutzt das Geheimgeschehen Profil 1. Fehlt das angeforderte Profil, nimmt das Spiel das erste eingerichtete Profil. Mit der Standardeinstellung wählt das Spiel selbst.',
        10: 'Im Pokémon-Bericht zeigt L die FP, R die DVs und SELECT die Statuswerte.',
        12: 'In den Pokémon-Märkten von Viola City und Ebenholz City stellst du mit einem Silberkronkorken einen DV auf 0 bis 31. Ein Goldkronkorken setzt alle sechs auf 31. Die neuen DVs sind vererbbar und können Kraftreserve ändern. Du verbrauchst nur bei einer Änderung einen Kronkorken.',
        15: 'In der Pension auf Route 34 kostet jeder FP 100. Senken und Zurücksetzen sind gratis. Klassisch erlaubt 252 FP pro Wert und 510 insgesamt. Unbegrenzt erlaubt 252 FP in jedem Wert. Senke vor dem Wechsel zu Klassisch alle FP und Kursziele über dem Limit.',
        18: 'Klassisch bietet eine Shiny-Chance von 1/512. Bei Pro beginnt deine Zielart mit 1/4096. Nach einer Kette von 10, 20 und 40 steigt die Chance ab der nächsten Begegnung auf 1/2048, 1/1024 und 1/512. Die Schwierigkeit spielt keine Rolle.',
        23: 'Drücke im Team-Menü R für den Zugriff auf die Boxen. Falls das nicht geht, nutze den PC im Pokémon-Center.',
        28: 'Mit Plus steigen die Level der Trainer-Pokémon. Einige Teams und neun Attacken bei sieben Trainern ändern sich. Bei Normal behalten sie ihre ursprünglichen Teams. Ein Pokéball markiert auch in Trainerkämpfen bereits gefangene Arten.',
        42: 'Im Änderungsprotokoll findest du die Korrekturen und Testergebnisse. Bekannte Probleme stehen in einer eigenen Liste.',
    },
}


def validate_inputs(locale,candidate,reference,contract):
    """Authenticate complete inputs before creating any output."""
    _need(locale in LOCALES and isinstance(candidate,bytes) and isinstance(reference,bytes),'manual arguments')
    target=contract.get('targets',{}).get(locale,{})
    _need((_sha(candidate),len(candidate))==(target.get('sha256'),target.get('bytes')),
          'candidate identity does not match target contract')
    sources=contract.get('sources',[]);ids=set()
    for row in sources:
        identity=row.get('id','')
        _need(isinstance(identity,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}',identity)
              and identity not in ids,'invalid/duplicate source ID')
        ids.add(identity)
        _need(isinstance(row.get('label'),str) and row['label'].strip()
              and re.fullmatch('[0-9a-f]{64}',row.get('sha256',''))
              and type(row.get('bytes')) is int and row['bytes']>0,'source identity fields')
    routes=contract.get('routes_by_target',{}).get(locale,[])
    _need(routes and len(set(routes))==len(routes) and set(routes)<=ids,'target source routes')
    identity=(_sha(reference),len(reference))
    clean_id=primary_sources(contract.get('version'))[locale]
    _need(any(r['id']==clean_id and identity==(r['sha256'],r['bytes']) for r in sources),
          'reference must be the matching clean retail baseline')
    _need(re.fullmatch(r'[0-9]+(?:\.[0-9]+){1,3}(?:-[A-Za-z0-9.]+)?',contract.get('version','')),'manual version')
    return target


def parse_evolutions(records):
    """Return stable species/slot/method/parameter/target tuples."""
    _need(len(records)>=494,'incomplete evolution archive');result=[]
    for species in range(1,494):
        _need(len(records[species])>=42,'truncated evolution record')
        for slot in range(7):
            method,parameter,target=struct.unpack_from('<3H',records[species],6*slot)
            if not method:continue
            _need(1<=method<=23 and 1<=target<=493,'invalid evolution method/target')
            result.append((species,slot,method,parameter,target))
    return result


def decode_learnset(raw):
    """Read native pairs losslessly, including deliberate repeated moves."""
    _need(raw and len(raw)%2==0,'learnset extent')
    words=struct.unpack('<'+'H'*(len(raw)//2),raw)
    _need(65535 in words,'learnset terminator')
    end=words.index(65535)
    _need(not any(words[end+1:]),'learnset trailing data')
    pairs=tuple((word>>9,word&511) for word in words[:end])
    _need(all(1<=level<=100 and 1<=move<=467 for level,move in pairs),'learnset pair')
    return pairs


def parse_species(personal,learnsets):
    _need(min(len(personal),len(learnsets))>=494,'incomplete species archives');rows=[]
    for number in range(1,494):
        raw=personal[number];_need(len(raw)==44,'personal record extent')
        rows.append(dict(id=number,stats=tuple(raw[:6]),types=tuple(raw[6:8]),
                         abilities=tuple(raw[22:24]),learnset=tuple(decode_learnset(learnsets[number]))))
    return rows


def _fnv(raw):
    value=2166136261
    for byte in raw:value=((value ^ byte)*16777619)&0xffffffff
    return value


def parse_trainers(headers,parties,level_table=None,strategy=None):
    """Read four native formats, exact Plus levels and installed SGT1 move deltas."""
    _need(len(headers)==len(parties),'trainer header/party count')
    _need(level_table is None or len(level_table)==256,'trainer level table')
    changes=defaultdict(list)
    if strategy is not None:
        _need(len(strategy)>=8,'strategy header');magic,nt,nm=struct.unpack_from('<IHH',strategy)
        _need(magic==0x31544753 and nt<=16 and nm<=32 and 8+nt*16+nm*8<=len(strategy),'strategy bounds')
        for i in range(nt):
            trainer,first,old_hash,new_hash,kind,count,size,n=struct.unpack_from('<HHIIBBBB',strategy,8+16*i)
            _need(trainer<len(parties) and kind==3 and count==6 and size==108 and n>0
                  and first+n<=nm,'strategy party contract')
            original=parties[trainer];changed=bytearray(original)
            _need(_fnv(original)==old_hash and len(original)==size,'strategy party preimage')
            for j in range(first,first+n):
                offset,before,after,reserved=struct.unpack_from('<4H',strategy,8+16*nt+8*j)
                _need(not reserved and offset%18 in (8,10,12,14) and offset<size-1 and after<=467
                      and struct.unpack_from('<H',changed,offset)[0]==before,'strategy move preimage')
                struct.pack_into('<H',changed,offset,after);changes[trainer].append((offset,after))
            _need(_fnv(changed)==new_hash,'strategy party result')
    rows=[]
    for identity,(header,raw) in enumerate(zip(headers,parties)):
        _need(len(header)>=20,'trainer header extent');kind,trainer_class,_,count=header[:4]
        _need(kind<=3 and count<=6,'trainer party format');stride=8+(8 if kind&1 else 0)+(2 if kind&2 else 0)
        _need(stride*count<=len(raw)<=stride*6 and len(raw)%stride==0,'trainer party extent');adjusted=bytearray(raw)
        for offset,value in changes[identity]:struct.pack_into('<H',adjusted,offset,value)
        maximum=max((struct.unpack_from('<H',raw,stride*i+2)[0] for i in range(count)),default=0);party=[]
        for slot in range(count):
            at=slot*stride;iv_scale,override,level,packed=struct.unpack_from('<BBHH',raw,at)
            _need(1<=packed&1023<=493 and 1<=level<=100,'trainer species/level');cursor=at+6
            item=struct.unpack_from('<H',raw,cursor)[0] if kind&2 else 0;cursor+=2 if kind&2 else 0
            moves=struct.unpack_from('<4H',raw,cursor) if kind&1 else ()
            plus_moves=struct.unpack_from('<4H',adjusted,cursor) if kind&1 else ()
            plus_level=max(level,min(100,level_table[maximum]-(maximum-level))) if level_table is not None else level
            party.append(dict(slot=slot,species=packed&1023,form=packed>>10,level=level,
                              plus_level=plus_level,item=item,moves=moves,plus_moves=plus_moves,
                              iv_scale=iv_scale,override=override,capsule=struct.unpack_from('<H',raw,at+stride-2)[0]))
        rows.append(dict(id=identity,**{'class':trainer_class},type=kind,party=party,unused_records=len(raw)//stride-count,
                         items=struct.unpack_from('<4H',header,4),ai=struct.unpack_from('<I',header,12)[0]))
    return rows


def parse_encounters(records,headers,swarms=None):
    """Join EncounterData to actual MapHeader mapsec IDs, never translated names.

    Layouts are documented by pret/pokeheartgold map_header.h and wild_encounter.h.
    Methods 6/7 are radio, 8/9/10 outbreaks and 11/12 night fishing overrides.
    """
    _need(len(headers)%24==0,'map header extent');result=[]
    for map_id in range(len(headers)//24):
        bank,section=headers[24*map_id],headers[24*map_id+18]
        if bank==255:continue
        _need(bank<len(records),'encounter bank outside archive');raw=records[bank]
        _need(len(raw)==196,'encounter bank extent')
        def add(method,time,slot,species,low,high,rate):
            if not species or not rate:return
            _need(1<=species<=493 and 1<=low<=high<=100,'encounter species/level')
            result.append((map_id,section,bank,method,time,slot,species,low,high,rate))
        for time in range(3):
            for slot in range(12):
                species=struct.unpack_from('<H',raw,20+24*time+2*slot)[0]
                add(0,time,slot,species,raw[8+slot],raw[8+slot],raw[0])
        for method,offset,number in ((1,0x64,5),(2,0x78,2),(3,0x80,5),(4,0x94,5),(5,0xA8,5)):
            for slot in range(number):
                low,high,species=struct.unpack_from('<BBH',raw,offset+slot*4)
                add(method,-1,slot,species,low,high,raw[method])
        for method,offset in ((6,0x5C),(7,0x60)):
            for pair in range(2):
                species=struct.unpack_from('<H',raw,offset+pair*2)[0]
                for slot in ((2,3) if pair==0 else (4,5)):
                    add(method,-1,slot,species,raw[8+slot],raw[8+slot],raw[0])
        for native,method,offset,slots,base,base_offset in (
                (0,8,0xBC,(0,1),0,None),(1,9,0xBE,(0,),1,0x64),
                (2,10,0xC2,(2,),3,0x80),(2,10,0xC2,(0,2,3),4,0x94),
                (2,10,0xC2,(0,1,2,3,4),5,0xA8)):
            if swarms is not None and (map_id,native) not in swarms:continue
            species=struct.unpack_from('<H',raw,offset)[0]
            for slot in slots:
                if base_offset is None:low=high=raw[8+slot]
                else:low,high=raw[base_offset+4*slot:base_offset+4*slot+2]
                add(method,base if method==10 else -1,slot,species,low,high,raw[base])
        night=struct.unpack_from('<H',raw,0xC0)[0]
        for method,base,offset,slot in ((11,4,0x94,3),(12,5,0xA8,1)):
            low,high=raw[offset+slot*4:offset+slot*4+2]
            add(method,2,slot,night,low,high,raw[base])
    return sorted(set(result))


def _arm_reader(rom):
    sections=rom.loadArm9().sections
    def read(address,size):
        found=[bytes(s.data[address-s.ramAddress:address-s.ramAddress+size]) for s in sections
               if s.ramAddress<=address and address+size<=s.ramAddress+len(s.data)]
        _need(len(found)==1 and len(found[0])==size,'unmapped native fact address')
        return found[0]
    return read


def native_selector_weights(image,base,entries=SELECTORS):
    """Enumerate 100 native selector rolls in bounded, isolated ARM memory.

    Only RNG and unsigned division are service seams. Branches and returns are
    real candidate instructions, so probabilities are never copied from an old
    PDF or inferred from translated labels. This measures ordinary slot weights,
    without lead-ability coercion or other encounter-generation modifiers.
    """
    from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
    from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP
    _need(0x02000000<=base and base+len(image)<0x02500000,'selector image extent')
    cpu=Uc(UC_ARCH_ARM,UC_MODE_THUMB);cpu.mem_map(0x02000000,0x500000);cpu.mem_write(base,bytes(image))
    stop,stack=0x02001000,0x024F0000
    def random(mu,address,size,state):
        mu.reg_write(UC_ARM_REG_R0,state['roll']);mu.reg_write(UC_ARM_REG_PC,mu.reg_read(UC_ARM_REG_LR))
    def divide(mu,address,size,state):
        numerator=mu.reg_read(UC_ARM_REG_R0);denominator=mu.reg_read(UC_ARM_REG_R1)
        _need(denominator==100,'selector divisor')
        mu.reg_write(UC_ARM_REG_R0,numerator//denominator);mu.reg_write(UC_ARM_REG_R1,numerator%denominator)
        mu.reg_write(UC_ARM_REG_PC,mu.reg_read(UC_ARM_REG_LR))
    state={'roll':0}
    cpu.hook_add(UC_HOOK_CODE,random,state,begin=0x0201FD44,end=0x0201FD44)
    cpu.hook_add(UC_HOOK_CODE,divide,state,begin=0x020F2998,end=0x020F2998)
    result={}
    for name,(entry,count) in entries.items():
        _need(base<=entry<base+len(image) and 1<=count<=12,'selector entry')
        weights=[0]*count
        for roll in range(100):
            state['roll']=roll;cpu.reg_write(UC_ARM_REG_R0,roll)
            cpu.reg_write(UC_ARM_REG_SP,stack);cpu.reg_write(UC_ARM_REG_LR,stop|1)
            cpu.emu_start(entry|1,stop,count=500)
            slot=cpu.reg_read(UC_ARM_REG_R0)
            _need(cpu.reg_read(UC_ARM_REG_PC)==stop and cpu.reg_read(UC_ARM_REG_SP)==stack
                  and 0<=slot<count,'selector return/slot')
            weights[slot]+=1
        result[name]=tuple(weights)
    return result


def parse_headbutt(records, headers):
    """Read three tree groups and verify the full native coordinate extent."""
    _need(len(records) == len(headers)//24, 'Headbutt map count')
    result=[]
    for map_id,raw in enumerate(records):
        _need(len(raw)>=4, 'Headbutt header')
        regular,secret=struct.unpack_from('<HH',raw)
        if not regular and not secret:
            _need(len(raw)==4,'Headbutt empty member');continue
        _need(len(raw)==76+24*(regular+secret),'Headbutt coordinate extent')
        for group in range(3):
            if (group<2 and not regular) or (group==2 and not secret):continue
            for slot in range(6):
                species,low,high=struct.unpack_from('<HBB',raw,4+24*group+4*slot)
                if not species:continue
                _need(1<=species<=493 and 1<=low<=high<=100,'Headbutt species/level')
                result.append((map_id,headers[map_id*24+18],group,slot,species,low,high))
    return result


def parse_contest(raw):
    """Read pre-National and Tuesday/Thursday/Saturday National contest sets."""
    _need(len(raw)==320,'Bug Contest encounter extent');result=[];previous=100
    for index in range(40):
        if index%10==0:previous=100
        species,low,high,rate,score=struct.unpack_from('<HBBBB',raw,8*index)
        _need(1<=species<=493 and 1<=low<=high<=100 and 0<=rate<previous,'Bug Contest species/level/rate')
        result.append((index//10,index%10,species,low,high,previous-rate,score))
        previous=rate
        if index%10==9:_need(rate==0,'Bug Contest uncovered rolls')
    return result


def parse_safari(records):
    """Read base/bonus rows and object-point gates without simulating saves."""
    result=[]
    for area,raw in enumerate(records):
        _need(len(raw)>=8,'Safari header');offset=8
        for method in range(5):
            count=raw[method];base=offset;bonus=base+120;conditions=bonus+12*count
            end=conditions+4*count
            _need(end<=len(raw),'Safari record extent')
            for is_bonus,number,start in ((0,10,base),(1,count,bonus)):
                for time in range(3):
                    for slot in range(number):
                        species,level=struct.unpack_from('<HH',raw,start+4*(time*number+slot))
                        if not species:continue
                        gate=tuple(raw[conditions+4*slot:conditions+4*slot+4]) if is_bonus else (0,0,0,0)
                        _need(1<=species<=493 and 1<=level<=100,'Safari species/level')
                        _need(not is_bonus or (1<=gate[0]<=4 and gate[2]<=4),'Safari object gate')
                        result.append((area,method,time,slot,is_bonus,species,level,gate))
            offset=end
        _need(offset==len(raw),'Safari trailing bytes')
    return result


def read_facts(candidate,charmap,*,include_guide=True):
    """Read cartridge data in memory without extraction directories or ROM writes."""
    rom=NintendoDSRom(candidate);archive=NARC(rom.getFileByName('a/0/2/7')).files
    chars,commands=_TEXT.load_charmap(charmap)
    def decode(words):
        row=_TEXT.render(list(words),chars,commands)
        _need(not row['controls'] and not row['unknown_codes'] and not row['malformed_controls'],
              'invalid native document name/text')
        return row['text']
    names={kind:[decode(row) for row in Bank(archive[bank]).words] for kind,bank in NAME_BANKS.items()}
    def rows(path):return NARC(rom.getFileByName(path)).files
    facts=dict(names=names,species=parse_species(rows('a/0/0/2'),rows('a/0/3/3')),
               evolutions=parse_evolutions(rows('a/0/3/4')) if include_guide else [],trainers=[],encounters=[],guide=[])
    if not include_guide:return facts
    arm=_arm_reader(rom);table=arm(MAP_HEADERS,MAP_COUNT*24)
    pointer=struct.unpack('<I',arm(0x02097F94,4))[0];sw=struct.unpack('<40H',arm(pointer,80))
    swarms=set(zip(sw[::2],sw[1::2]));_need(all(0<=m<MAP_COUNT and 0<=v<=2 for m,v in swarms),'native swarm mapping')
    facts['encounters']=parse_encounters(rows('a/0/3/7'),table,swarms)
    overlay=rom.loadArm9Overlays([2])[2]
    facts['weights']=native_selector_weights(overlay.data,overlay.ramAddress)
    facts['headbutt']=parse_headbutt(rows('a/2/5/2'),table)
    facts['contest']=parse_contest(rom.getFileByName('data/mushi/mushi_encount.bin'))
    facts['safari']=parse_safari(rows('a/2/3/0'))
    facts['trainers']=parse_trainers(rows('a/0/5/5'),rows('a/0/5/6'),arm(0x023D8500,256),arm(0x023D6600,512))
    _need(len(archive)>829 and archive[829][:4]==b'SGG1','candidate Guide member 829 missing')
    for category in read_content(archive[829]):
        category['title']=decode(category['title'])
        for entry in category['entries']:
            entry['title']=decode(entry['title'])
            for page in entry['pages']:page['lines']=[decode(line) for line in page['lines']]
        facts['guide'].append(category)
    # These native, localized names explain radio and outbreak variants.
    names['radio']=[_TEXT.render(row,chars,commands)['text'] for row in Bank(archive[416]).words]
    names['swarm']=[decode(Bank(archive[171]).words[11])]
    names['safari_area']=[decode(row) for row in Bank(archive[428]).words]
    names['safari_object']=[decode(row) for row in Bank(archive[430]).words[14:38]]
    return facts


def normalized_rows(facts):
    """Return numerical facts independently of translated names or line wrapping."""
    graph=sorted((c['id'],e['id'],tuple(sorted({p['reference'] for p in e['pages']})))
                 for c in facts['guide'] for e in c['entries'])
    return dict(species=facts['species'],evolutions=facts['evolutions'],trainers=facts['trainers'],
                encounters=facts['encounters'],guide=graph,
                **{key:facts.get(key,[]) for key in ('headbutt','contest','safari','weights')})


def _name(facts,kind,number):
    try:return facts['names'][kind][number]
    except (IndexError,KeyError) as exc:raise ValueError(f'native {kind} name missing for {number}') from exc


def _paragraphs(entry):
    """Rejoin screen-wrapped text without inventing paragraph boundaries."""
    paragraphs=[]
    for page in entry['pages']:
        for line in page['lines']:
            if line.startswith('- ') or not paragraphs:paragraphs.append(line)
            else:paragraphs[-1]+=' '+line
    return paragraphs


def pdf_text(text):
    """Expand native PK/MN ligatures and use portable, meaningful sex tokens."""
    return unicodedata.normalize('NFKC',str(text).replace('₧₦','Pokémon').replace('♀','(F)').replace('♂','(M)'))


def render_facts(locale,facts,baseline,contract,output,*,_player_package=False,_shared_guides=False):
    """Render already-read facts; render_manuals authenticates cartridge inputs."""
    import reportlab
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,Image
    from io import BytesIO
    _need(reportlab.Version=='4.4.9','ReportLab 4.4.9 required')
    words=(load_player_documents(locale,combined=combined_layout(contract), version=contract['version'])
           if (_player_package or _shared_guides) else load_documents(locale));label=lambda key:words['d:label:'+key];output=Path(output)
    if output.exists() or output.is_symlink():raise FileExistsError(output)
    fontroot=Path(reportlab.__file__).parent/'fonts'
    for name,file in [('SGPDoc','Vera.ttf'),('SGPDocBold','VeraBd.ttf')]:
        if name not in pdfmetrics.getRegisteredFontNames():pdfmetrics.registerFont(TTFont(name,str(fontroot/file)))
    st=getSampleStyleSheet()
    st.add(ParagraphStyle(name='BodyDoc',fontName='SGPDoc',fontSize=9,leading=13,spaceAfter=8,textColor=colors.HexColor('#26343A')))
    st.add(ParagraphStyle(name='CellDoc',parent=st['BodyDoc'],fontSize=7,leading=10,spaceAfter=0))
    st.add(ParagraphStyle(name='MetaDoc',parent=st['BodyDoc'],fontSize=7,leading=10,textColor=colors.HexColor('#52646A')))
    for key in ['Title','Heading1','Heading2']:
        st[key].fontName='SGPDocBold';st[key].textColor=colors.HexColor('#16656B');st[key].keepWithNext=True
    st['Title'].fontSize=25;st['Title'].leading=30;st['Title'].spaceAfter=18
    st['Heading2'].fontSize=13;st['Heading2'].leading=17;st['Heading2'].spaceBefore=10
    def p(text,style='BodyDoc'):
        text=pdf_text(text)
        supported=pdfmetrics.getFont('SGPDoc').face.charToGlyph
        _need(all(c.isspace() or ord(c) in supported for c in text),'unsupported PDF font glyph')
        value=escape(text).replace('\n','<br/>')
        value=re.sub(r'(https://[^\s<>]+)',r'<link href="\1" color="#16656B">\1</link>',value)
        return Paragraph(value,st[style])
    width=A4[0]-84
    def table(headers,rows,weights=None):
        if not rows:return [p(label('none'))]
        weights=weights or [1]*len(headers)
        data=[[p(x,'CellDoc') for x in headers]]+[[p(x,'CellDoc') for x in row] for row in rows]
        t=Table(data,colWidths=[width*x/sum(weights) for x in weights],repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E8F2F2')),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F8F5ED')]),
            ('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),0.7,colors.HexColor('#BC8D27')),
            ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
        return [t,Spacer(1,10)]
    version=contract['version'];target=contract['targets'][locale]
    titles=[label(k) for k in ('installation','news','events','pokemon','locations','evolutions','items','trainers','gameplay')]
    stories=[[p(title,'Title'),p(label('candidate_note'),'MetaDoc')] for title in titles]
    for index in range(14):
        text=words[f'd:install:{index}'].format(version=version,language=locale,target_sha256=target['sha256'],
            target_name=target.get('name',''),target_bytes=target['bytes'])
        stories[0].append(p(text,'Heading2' if index in (0,11,12) else 'BodyDoc'))
        if index==11 and not _player_package:
            byid={r['id']:r for r in contract['sources']}
            routes=[byid[i] for i in contract['routes_by_target'][locale]]
            stories[0]+=table([label('source'),'SHA-256',label('item')],
                [(r['label'],r['sha256'],'Patch/'+r['id']+'.xdelta') for r in routes],[2,4,3])
    stories[0].append(p(words['d:install:14']))
    if version in STAGED:
        stories[1] = stories[1][:1]  # Omit the build note on the player-facing page.
    for i in range(46):
        if version in STAGED and i in (5, 24):  # Old retrospective and duplicate PC shortcut.
            continue
        stories[1].append(p(words[f'd:news:{i}'],'Heading2' if i in (0,2,6,11,17,22,25,30,34,38,43) else 'BodyDoc'))
    def write_stories(stories,start=0):
        output.parent.mkdir(parents=True,exist_ok=True)
        paths=[output/(name+'-'+version+'-'+locale+'.pdf') for name in FILENAMES[start:start+len(stories)]]
        with tempfile.TemporaryDirectory(prefix='.manuals-',dir=output.parent) as temp:
            temp=Path(temp)
            for index,path in enumerate(paths):
                def footer(canvas,doc):
                    canvas.setStrokeColor(colors.HexColor('#BC8D27'));canvas.line(42,37,A4[0]-42,37)
                    canvas.setFont('SGPDoc',7);canvas.setFillColor(colors.HexColor('#52646A'))
                    canvas.drawString(42,24,'SACRED GOLD PLUS '+version+' | '+locale)
                    canvas.drawRightString(A4[0]-42,24,label('page')+' '+str(doc.page))
                with (temp/path.name).open('xb') as stream:
                    document=SimpleDocTemplate(stream,pagesize=A4,leftMargin=42,rightMargin=42,topMargin=44,bottomMargin=50,
                        invariant=1,title='Sacred Gold Plus '+version+' - '+titles[start+index],author='Sacred Gold Plus contributors')
                    document.build(stories[index],onFirstPage=footer,onLaterPages=footer)
            output.mkdir(exist_ok=False)
            for path in paths:os.link(temp/path.name,path)
        return paths
    if _player_package:
        from distribution.pack import image_file_bytes
        st.add(ParagraphStyle(name='WalkDoc',parent=st['BodyDoc'],fontSize=10,leading=14,spaceAfter=9))
        st.add(ParagraphStyle(name='CodeDoc',parent=st['BodyDoc'],fontName='Courier',fontSize=8,leading=12))
        def w(key,style='WalkDoc'):
            return p(words['d:walk:'+key].format(package_revision=contract.get('package_revision','r2')),style)
        def picture(name,picture_width):
            stream=BytesIO(image_file_bytes(name));shot=Image(stream)
            shot._sgp_source=stream;shot.drawHeight*=picture_width/shot.drawWidth
            shot.drawWidth=picture_width;shot.hAlign='CENTER'
            return shot
        patch=f'Patch/Sacred-Gold-Plus-{version}-{locale}.xdelta'
        clean_id = primary_sources(version)[locale]
        source = next(row for row in contract['sources'] if row['id'] == clean_id)
        folder=contract.get('locales',{}).get(locale,{}).get('folder',locale)
        walk=[p(titles[0],'Title'),p(words['d:install:0'].format(version=version),'MetaDoc'),
              w('h1','Heading2'),w('download'),
              p('https://github.com/Umberto-DEV/sacred-gold-plus/releases'),w('extract')]
        walk+=table(['',''],[
            ('DIR',folder+'/'),('PDF',f'Installation-{version}-{locale}.pdf'),
            ('PDF',f'Whats-New-{version}-{locale}.pdf'),('DIR','Patch/'),
            ('Patch',patch),('DIR','Cheats/'),('DIR','Credits-and-Licenses/')],[1,8])
        walk += [w('files'),p(words['d:install:3'],'WalkDoc'),w('backup'),
                 PageBreak(),w('h2','Heading2'),w('sha_what'),w('sha_where'),
                 w('browser_h','Heading2'),w('browser'),
                 p('https://emn178.github.io/online-tools/sha256_checksum.html'),w('mac_h','Heading2'),w('mac'),
                 p('shasum -a 256 "/path/to/HeartGold.nds"','CodeDoc'),
                 w('windows_h','Heading2'),w('windows'),
                 p(r"(Get-FileHash -Algorithm SHA256 -LiteralPath 'C:\Games\HeartGold.nds').Hash",'CodeDoc'),
                 w('hash_warn'),PageBreak(),w('h3','Heading2'),w('choose')]
        if version in STAGED:
            walk.append(p(f'Optional-Updaters/{folder}/README-Updater.txt','CodeDoc'))
        walk += [w('ref_a','Heading2'),p(source['label'],'WalkDoc'),
                 p('SHA-256: '+source['sha256'],'CodeDoc'),p(patch,'CodeDoc'),w('stop'),
                 p(words['d:install:2'],'WalkDoc'),p(words['d:install:10'],'WalkDoc'),
                 PageBreak(),w('h4','Heading2'),w('apply_intro'),
                 p('https://www.marcrobledo.com/RomPatcher.js/'),w('select'),
                 picture('install-rom-patcher.jpg',390),Spacer(1,9),w('settings'),
                 picture('install-patcher-settings.jpg',220),Spacer(1,7),
                 w('capture','MetaDoc'),w('save_output'),
                 PageBreak(),w('h5','Heading2'),w('verify'),w('ref_b','Heading2'),
                 p(words['d:install:13'].format(version=version,language=locale,
                     target_sha256=target['sha256'],target_name=target['name'],target_bytes=target['bytes']),'WalkDoc'),
                 w('firstplay'),PageBreak(),w('h6','Heading2'),w('copy'),
                 p('SGP-update-test.nds\nSGP-update-test.sav','CodeDoc'),
                 p(words['d:install:7'],'WalkDoc'),p(words['d:install:8'],'WalkDoc'),
                 w('update_note'),p(words['d:install:9'],'WalkDoc'),
                 PageBreak(),w('h7','Heading2'),w('trouble'),w('help'),
                 p('https://github.com/Umberto-DEV/sacred-gold-plus/issues'),
                 w('offline_h','Heading2'),w('offline'),p('https://github.com/jmacd/xdelta'),
                 p(f'xdelta3 -d -D -R -s "source.nds" "{patch}" "patched.nds"','CodeDoc'),
                 p(f'.\\xdelta3.exe -d -D -R -s "source.nds" "{patch}" "patched.nds"','CodeDoc'),
                 Spacer(1,12),p(label('credits'),'Heading2'),
                 p(label('credits_note'),'MetaDoc'),p(words['d:news:45'],'MetaDoc')]
        stories[0]=walk
        return write_stories(stories[:2])
    def guide_section(story,cids):
        for category in facts['guide']:
            if category['id'] not in cids:continue
            story.append(p(category['title'],'Heading1'))
            for entry in sorted(category['entries'],key=lambda row:row['id']):
                story.append(p(entry['title'],'Heading2'));story.extend(p(t) for t in _paragraphs(entry))
    for i,cids in [(2,{3}),(6,{2}),(8,{1,2,3,4})]:
        stories[i].append(p(label('event_note')));guide_section(stories[i],cids)
    for i in (3,4,5,7):stories[i].append(p(label('same_data')))
    original={r['id']:r for r in baseline['species']}
    for row in facts['species']:
        before=original.get(row['id']);_need(before is not None,'reference species row missing')
        if row==before:continue
        stories[3].append(p(f'{row["id"]:03d} '+_name(facts,'pokemon',row['id']),'Heading2'));details=[]
        if row['types']!=before['types']:
            details.append((label('type'),' / '.join(_name(facts,'type',x) for x in before['types']),
                            ' / '.join(_name(facts,'type',x) for x in row['types'])))
        for n,(old,new) in enumerate(zip(before['stats'],row['stats'])):
            if old!=new:details.append((_name(facts,'stat',n),str(old),str(new)))
        if row['abilities']!=before['abilities']:
            details.append((label('ability'),' / '.join(_name(facts,'ability',x) for x in before['abilities'] if x),
                            ' / '.join(_name(facts,'ability',x) for x in row['abilities'] if x)))
        if details:stories[3]+=table([label('parameter'),label('before'),label('after')],details,[2,3,3])
        if row['learnset']!=before['learnset']:
            stories[3]+=table([label('level'),label('move')],[(str(l),_name(facts,'move',m)) for l,m in row['learnset']],[1,4])
    def method_name(method,time):
        native_move=lambda number:_name(facts,'move',number)
        names={0:label('grass'),1:label('water'),2:native_move(249),3:label('old_rod'),4:label('good_rod'),5:label('super_rod')}
        if method in names:return names[method]
        if method in (6,7):return _name(facts,'radio',0)+' '+str(method-5)
        if method in (8,9,10):return _name(facts,'swarm',0)+' / '+names[{8:0,9:1,10:time}[method]]
        return names[4 if method==11 else 5]+' / '+label('night')
    stories[4]+=[p(label('coverage'),'Heading2'),p(label('encounter_note')),p(label('event_note'))]
    for radio in (10,11):
        if len(facts['names'].get('radio',[]))>radio:
            stories[4].append(p(_name(facts,'radio',radio).replace('\\n',' ').replace('\\r',' ')))
    locrows=[]
    for mid,section,bank,method,time,slot,species,low,high,rate in facts['encounters']:
        period=label({0:'morning',1:'day',2:'night'}[time]) if method==0 else ''
        selector=('land' if method in (0,6,7,8) else 'surf' if method in (1,9)
                  else 'rock' if method==2 else 'fish')
        weight=facts['weights'][selector][slot]
        locrows.append((_name(facts,'map',section)+f' #{mid}',method_name(method,time)+((' / '+period) if period else ''),
                        str(slot+1),f'{species:03d} '+_name(facts,'pokemon',species),str(low),str(high),str(weight)))
    stories[4]+=table([label('map'),label('method'),'#',label('species'),
                      label('minimum'),label('maximum'),'%'],locrows,[3,3,0.8,3,1.4,1.4,0.8])
    if facts.get('headbutt'):
        stories[4]+=[p(_name(facts,'move',29),'Heading1'),p(label('headbutt_note'))]
        stories[4]+=table([label('map'),label('method'),'#',label('species'),
                          label('minimum'),label('maximum'),'%'],
            [(_name(facts,'map',section)+f' #{mid}',str(group+1),str(slot+1),_name(facts,'pokemon',species),
              str(low),str(high),str(facts['weights']['headbutt'][slot]))
             for mid,section,group,slot,species,low,high in facts['headbutt']],[3,1.2,0.8,3,1.4,1.4,0.8])
    if facts.get('contest'):
        stories[4]+=[p(_name(facts,'item',499),'Heading1'),p(label('contest_note'))]
        stories[4]+=table([label('method'),label('species'),label('minimum'),label('maximum'),'%'],
            [(str(group),_name(facts,'pokemon',species),str(low),str(high),str(rate))
             for group,slot,species,low,high,rate,score in facts['contest']],[1,3,1,1,1])
    if facts.get('safari'):
        stories[4]+=[p('Safari','Heading1'),p(label('safari_note'))]
        objects=[(str(group+1),' / '.join(_name(facts,'safari_object',i) for i in range(group*3,group*3+3)))
                 for group in range(4)]
        stories[4]+=table([label('number'),label('item')],objects,[1,5])
        for area in sorted({row[0] for row in facts['safari']}):
            stories[4].append(p(_name(facts,'safari_area',area),'Heading2'))
            safari_rows=[]
            # Base duplicate slots may share display rows; bonus priority remains explicit.
            seen=set()
            for a,method,time,slot,bonus,species,level,gate in facts['safari']:
                if a!=area:continue
                key=(method,time,bonus,slot if bonus else 0,species,level,gate)
                if key in seen:continue
                seen.add(key)
                kind=0 if method==0 else (1 if method==1 else method+1)
                period=label({0:'morning',1:'day',2:'night'}[time])
                condition=' + '.join(f'[{gate[i]}] >= {gate[i+1]}' for i in (0,2) if gate[i]) or '-'
                if bonus:condition=f'{slot+1}: '+condition
                safari_rows.append((method_name(kind,-1)+' / '+period,_name(facts,'pokemon',species),str(level),condition))
            stories[4]+=table([label('method'),label('species'),label('level'),label('parameter')],safari_rows,[3,3,1,3])
    guide_section(stories[4],{3})
    evorows=[]
    for species,slot,method,param,target_id in facts['evolutions']:
        names=lambda kind,number:_name(facts,kind,number)
        evorows.append((f'{species:03d} '+names('pokemon',species),evolution_description(method,param,names,locale),
                        f'{target_id:03d} '+names('pokemon',target_id)))
    stories[5]+=table([label('species'),label('parameter'),label('target')],evorows,[2,4,2])
    stories[7].append(p(words['d:news:28']))
    for trainer in facts['trainers']:
        if not trainer['party']:continue
        title=f'{trainer["id"]:03d} '+_name(facts,'class',trainer['class'])+' '+_name(facts,'trainer',trainer['id'])
        stories[7].append(p(title,'Heading2'));team=[]
        for mon in trainer['party']:
            name=_name(facts,'pokemon',mon['species'])+(f' [{mon["form"]}]' if mon['form'] else '')
            moves=' / '.join(_name(facts,'move',m) for m in mon['moves'] if m) or label('level')
            if mon['plus_moves']!=mon['moves']:
                moves+='\nPlus: '+' / '.join(_name(facts,'move',m) for m in mon['plus_moves'] if m)
            team.append((name,f'{mon["level"]} / {mon["plus_level"]}',
                         _name(facts,'item',mon['item']) if mon['item'] else label('none'),moves))
        stories[7]+=table([label('species'),label('level')+' / Plus',label('item'),label('move')],team,[2,1,2,4])
    for index,story in enumerate(stories):
        if index==1:continue  # The news source already contains its full credits.
        story += [Spacer(1,18),p(label('credits'),'Heading2'),p(label('credits_note'),'MetaDoc'),p(words['d:news:45'],'MetaDoc')]
    return write_stories(stories[2:],2) if _shared_guides else write_stories(stories)


def render_manuals(locale: str,candidate: bytes,reference: bytes,charmap: Path,
                   contract: dict,output: Path) -> list[Path]:
    """Authenticate inputs and create nine new PDFs, never replacing existing files."""
    validate_inputs(locale,candidate,reference,contract);load_documents(locale)
    facts=read_facts(candidate,charmap);baseline=read_facts(reference,charmap,include_guide=False)
    return render_facts(locale,facts,baseline,contract,output)



def render_player_documents(locale: str,candidate: bytes,reference: bytes,charmap: Path,
                            contract: dict,output: Path) -> list[Path]:
    """Authenticate and render only r2 installation/news PDFs with one clean route.

    The signature matches render_manuals for callers. No cartridge tables or
    Guide prose are needed, so charmap is intentionally not read in this mode.
    Historical nine-document rendering and its copy remain unchanged.
    """
    target=validate_inputs(locale,candidate,reference,contract)
    name=target.get('name','')
    _need(isinstance(name,str) and re.fullmatch(r'[^/\\\x00-\x1f]+\.nds',name)
          and name not in ('.','..') and contract['version'] in name,'player target filename')
    _need(primary_sources(contract['version'])[locale] in contract['routes_by_target'][locale],
          'player clean source route')
    load_player_documents(locale,combined=combined_layout(contract), version=contract['version'])
    return render_facts(locale,None,None,contract,output,_player_package=True)



def render_shared_guides(locale: str,candidate: bytes,reference: bytes,charmap: Path,
                         contract: dict,output: Path) -> list[Path]:
    """Create only the seven shared English guides with current r2 notices."""
    _need(locale=='EN','shared guides must use English')
    validate_inputs(locale,candidate,reference,contract);load_player_documents(locale, combined=contract.get('version') in R1, version=contract['version'])
    facts=read_facts(candidate,charmap);baseline=read_facts(reference,charmap,include_guide=False)
    return render_facts(locale,facts,baseline,contract,output,_shared_guides=True)
