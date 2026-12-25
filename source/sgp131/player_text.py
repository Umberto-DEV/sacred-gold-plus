"""Successor copy for the two training entries and the custom Options screens."""
from . import ui_copy

# Keep the IDs used by the controller. Tips describe the effect of a choice.
COPY = {
    'EN': {
        93: 'Apply your changes and exit to start the search.',
        94: 'Keep your changes or discard them?',
        95: 'Apply these changes and exit?',
        96: 'Your search starts once you’re back in the field and free to move.',
        110: 'Shift lets you switch after a KO in a Trainer battle. Set skips the prompt.',
        112: 'Use L as A outside this menu. Here, L/R switch sections and A confirms.',
        114: 'Plus raises Trainer levels and changes some teams and movesets.',
        115: 'Plus raises wild Pokémon levels, up to Lv. 100.',
        116: 'Keep both Pokémon moving while you pick a move.',
        117: 'Smooth spreads NPC loading over several frames as you enter a new area.',
        118: 'Use the default Wi-Fi connection or a saved connection in slot 2 or 3.',
        119: 'Classic uses fixed 1/512 odds. In Pro, shiny odds for your target improve at chains of 10, 20 and 40.',
        120: 'Pick a species you’ve seen in this area. Switching modes or targets resets your chain and search charge.',
        122: 'Catch or KO your target to build a chain of up to 40. Running away or encountering another species breaks it.',
        123: 'Pro shiny odds start at 1/4096. At 10, 20 and 40, they rise to 1/2048, 1/1024 and 1/512.',
        124: 'Walk 40 steps to recharge. Changing your target or mode resets the charge.',
        4001: ('Poké Marts in Violet and Blackthorn.', 'A Silver Cap sets one IV to 31 or a value you pick. A Gold Cap maxes all six.',
               'These IVs pass down through breeding and can change Hidden Power. No Eggs.'),
        4002: ('Route 34 Day Care. Each EV costs 100. Lowering or resetting EVs is free.',
               'Classic caps EVs at 252 per stat and 510 total. Unlimited allows 252 in all six stats.',
               'To switch back, lower any EVs or training goals over the cap first.'),
    },
    'IT': {
        38: 'Classico',
        93: 'Applica le modifiche ed esci per avviare la ricerca.',
        94: 'Vuoi applicare le modifiche o scartarle?',
        95: 'Applicare le modifiche e uscire?',
        96: 'La ricerca parte appena puoi muoverti.',
        110: 'Con Cambio puoi sostituire il tuo Pokémon dopo un KO nelle lotte contro gli Allenatori. Con Fisso salti la domanda.',
        112: 'Usa L al posto di A. In questo menu cambi sezione con L/R e confermi con A.',
        114: 'Con Plus gli Allenatori hanno Pokémon di livello più alto. Alcuni cambiano squadra o mosse.',
        115: 'Plus alza il livello dei Pokémon selvatici fino a un massimo di 100.',
        116: 'I Pokémon si muovono anche mentre scegli la mossa.',
        117: 'Il gioco carica i personaggi un po’ alla volta quando cambi zona.',
        118: 'Scegli la connessione Wi-Fi predefinita oppure la 2 o la 3.',
        119: 'Classico resta a 1/512. Con Pro, a 10, 20 e 40 in catena hai più probabilità di trovare la specie scelta in versione cromatica.',
        120: 'Scegli una specie già vista in zona. Se cambi modalità o bersaglio, azzeri la catena e la carica.',
        122: 'Cattura o manda KO il bersaglio per allungare la catena fino a 40. Se fuggi o incontri un’altra specie, la catena si spezza.',
        123: 'Con Pro parti da 1/4096. A 10, 20 e 40 sali a 1/2048, 1/1024 e 1/512.',
        124: 'Bastano 40 passi per ricaricare la ricerca. Se cambi modalità o bersaglio, riparti da zero.',
        4001: ('Pokémon Market di Violapoli ed Ebanopoli.',
               'Tappo d’argento per un IV a scelta, da 0 a 31. Tappo d’oro per tutti e sei a 31.',
               'Gli IV si ereditano e possono cambiare Introforza. Uova escluse.'),
        4002: ('Pensione, Percorso 34. Un EV costa 100. Riduzioni e azzeramento gratis.',
               'Classico ammette 252 EV per statistica e 510 totali. Illimitato consente 252 EV in tutte e sei.',
               'Per tornare a Classico, riduci gli EV e gli obiettivi oltre il limite.'),
    },
    'FR': {
        93: 'Valide tes choix et quitte le menu pour lancer la recherche.',
        94: 'Garder les changements ou les annuler ?',
        95: 'Appliquer les changements et quitter ?',
        96: 'La recherche démarre dès que tu peux te déplacer.',
        110: 'En mode Choix, tu peux changer de Pokémon après un K.O. contre un Dresseur. En mode Défini, le combat continue.',
        112: 'Utilise L à la place de A. Ici, L/R changent de rubrique et A valide.',
        114: 'En mode Plus, les Pokémon des Dresseurs gagnent des niveaux. Certaines équipes et capacités changent aussi.',
        115: 'Le mode Plus augmente le niveau des Pokémon sauvages, jusqu’au N. 100.',
        116: 'Les deux Pokémon bougent pendant que tu choisis une capacité.',
        117: 'Le jeu charge les personnages progressivement quand tu changes de zone.',
        118: 'Utilise la connexion Wi-Fi par défaut ou la connexion 2 ou 3.',
        119: 'En Classique, les chances sont de 1/512. En Pro, tes chances de trouver un chromatique augmentent quand ta chaîne atteint 10, 20 et 40.',
        120: 'Choisis une espèce déjà vue ici. Changer de mode ou de cible remet la chaîne et la charge à zéro.',
        122: 'Capture ta cible ou mets-la K.O. pour prolonger la chaîne, jusqu’à 40. Fuir ou croiser une autre espèce brise la chaîne.',
        123: 'En Pro, tu pars de 1/4096. À 10, 20 et 40, tu passes à 1/2048, 1/1024 puis 1/512.',
        124: 'Fais 40 pas pour recharger la recherche. Si tu changes de cible ou de mode, la charge retombe à zéro.',
        4001: ('Boutiques Pokémon de Mauville et d’Ébènelle.',
               'Capsule d’Argent pour un IV de 0 à 31. Capsule d’Or pour les six à 31.',
               'Ces IV sont héréditaires et peuvent changer Puissance Cachée. Pas d’Œufs.'),
        4002: ('Pension, Route 34. Un EV coûte 100. Retirer des EV est gratuit.',
               'Classique autorise 252 EV par stat et 510 au total. Sans limite permet 252 EV partout.',
               'Avant de revenir en Classique, baisse les EV et les objectifs en trop.'),
    },
    'ES': {
        93: 'Aplica los cambios y sal para iniciar la búsqueda.',
        94: '¿Quieres aplicar los cambios o descartarlos?',
        95: '¿Aplicar los cambios y salir?',
        96: 'La búsqueda empezará en cuanto puedas moverte.',
        110: 'Con Cambiar puedes sacar otro Pokémon tras debilitar al de un Entrenador. Con Mantener sigues sin que te pregunten.',
        112: 'Usa L en vez de A. Aquí cambias de sección con L/R y confirmas con A.',
        114: 'En Plus, los Pokémon de los Entrenadores suben de nivel. También cambian algunos equipos y movimientos.',
        115: 'Plus sube el nivel de los Pokémon salvajes hasta un máximo de 100.',
        116: 'Los dos Pokémon se mueven mientras eliges un movimiento.',
        117: 'Al cambiar de zona, el juego carga a los personajes poco a poco.',
        118: 'Usa la conexión Wi-Fi predeterminada o elige la conexión 2 o 3.',
        119: 'En Clásico, la probabilidad es de 1/512. En Pro, es más fácil encontrar a tu objetivo variocolor al encadenar 10, 20 y 40.',
        120: 'Elige una especie que hayas visto aquí. Si cambias de modo o de objetivo, pierdes la cadena y la carga.',
        122: 'Captura o debilita a tu objetivo para alargar la cadena hasta 40. Si huyes o te sale otra especie, se rompe.',
        123: 'En Pro empiezas con 1/4096. Al llegar a 10, 20 y 40, subes a 1/2048, 1/1024 y 1/512.',
        124: 'Da 40 pasos para recargar la búsqueda. Si cambias de modo o de objetivo, vuelves a cero.',
        4001: ('Tiendas Pokémon de Ciudad Malva y Ciudad Endrino.',
               'La Chapa Plateada ajusta un IV de 0 a 31. La Dorada pone los seis a 31.',
               'Estos IV se heredan y pueden cambiar Poder Oculto. No se admiten Huevos.'),
        4002: ('Guardería, Ruta 34. Cada EV cuesta 100. Quitar EV es gratis.',
               'Clásico permite 252 EV por stat y 510 en total. Sin límite permite 252 en las seis.',
               'Para volver a Clásico, baja los EV y objetivos que pasen del límite.'),
    },
    'DE': {
        93: 'Übernimm die Änderungen und schließe das Menü, um die Suche zu starten.',
        94: 'Änderungen übernehmen oder verwerfen?',
        95: 'Änderungen übernehmen und Menü schließen?',
        96: 'Die Suche startet, sobald du dich wieder bewegen kannst.',
        110: 'Mit Wechsel kannst du nach einem K.O. im Trainerkampf dein Pokémon wechseln. Sonst kämpfst du ohne Nachfrage weiter.',
        112: 'L ersetzt A. Hier wechselst du mit L/R den Abschnitt und bestätigst mit A.',
        114: 'Mit Plus sind die Pokémon der Trainer auf einem höheren Level. Auch einige Teams und Attacken ändern sich.',
        115: 'Plus erhöht das Level wilder Pokémon bis maximal Level 100.',
        116: 'Beide Pokémon bewegen sich, während du eine Attacke auswählst.',
        117: 'Beim Gebietswechsel lädt das Spiel die Figuren nach und nach.',
        118: 'Nutze die voreingestellte Wi-Fi-Verbindung oder Verbindung 2 oder 3.',
        119: 'Klassisch bietet eine Shiny-Chance von 1/512. Mit Pro steigt sie für dein Ziel bei einer Kette von 10, 20 und 40.',
        120: 'Wähle eine Art, die du hier schon gesehen hast. Ein Wechsel von Modus oder Ziel setzt Kette und Ladung zurück.',
        122: 'Fange oder besiege dein Ziel, um die Kette auf bis zu 40 zu erhöhen. Flucht oder eine andere Art bricht die Kette.',
        123: 'Mit Pro startest du bei 1/4096. Bei 10, 20 und 40 steigt die Chance auf 1/2048, 1/1024 und 1/512.',
        124: 'Nach 40 Schritten ist die Suche bereit. Ein Wechsel von Modus oder Ziel setzt die Ladung zurück.',
        4001: ('Pokémon-Märkte in Viola City und Ebenholz City.',
               'Ein Silberkronkorken setzt einen DV auf 0 bis 31, ein Goldkronkorken alle sechs auf 31.',
               'Diese DVs sind vererbbar und können Kraftreserve ändern. Keine Eier.'),
        4002: ('Pension, Route 34. Ein FP kostet 100. Senken und Zurücksetzen sind gratis.',
               'Klassisch erlaubt 252 FP pro Wert und 510 insgesamt, Unbegrenzt 252 auf allen sechs Werten.',
               'Vor dem Wechsel zu Klassisch musst du überzählige FP und Kursziele senken.'),
    },
}


def compile_text(language, encode, widths):
    """Wrap with actual font advances and keep complete paragraphs on the same page."""
    tips, guide = {}, {}
    for key, text in COPY[language].items():
        if key < 4000:
            wrapped = ui_copy._wrap(text, encode, widths, 224)
            words, sizes = ui_copy._lines(wrapped, encode, widths)
            if max(sizes) > 224 or len(sizes) > (2 if key < 108 else 7):
                raise ValueError(f'Options overflow {language} {key}')
            tips[key] = tuple(words)
            continue
        pages = []
        for paragraph in text:
            lines = ui_copy._wrap(paragraph, encode, widths, 208).splitlines()
            if len(lines) > 7:
                raise ValueError(f'Guide overflow {language} {key}')
            if not pages or len(pages[-1]['lines']) + len(lines) > 7:
                pages.append(dict(lines=[], reference=1113 if key == 4001 else 0))
            pages[-1]['lines'].extend(tuple(encode(line)) for line in lines)
        guide[key] = pages
    return tips, guide
