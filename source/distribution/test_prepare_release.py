"""Successor staging checks use small temporary files, never retail data."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock
import zipfile

if __package__:
    from . import pack, player_package, prepare_release as prepare, test_player_package as fixtures
else:
    import pack
    import player_package
    import prepare_release as prepare
    import test_player_package as fixtures
from distribution import illustrated_guides as guides


class PrepareReleaseTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.game = dict(schema=1, version='1.3.5', targets={})
        for locale in pack.MULTILINGUAL_LOCALES:
            data = locale.encode()
            self.game['targets'][locale] = dict(name=f'Sacred Gold Plus 1.3.5 {locale}.nds',
                                                bytes=len(data), sha256=hashlib.sha256(data).hexdigest())

    def test_release_notes_use_the_actual_route_graph_and_tag(self):
        notes = prepare.release_notes('1.3.5')
        self.assertIn('230 direct routes from 46 recognized', notes)
        self.assertIn('HeartGold USA', notes)
        self.assertNotIn('<language>', notes)  # GitHub strips this as an HTML tag.
        for locale in pack.MULTILINGUAL_LOCALES:
            self.assertIn(f'`Installation-1.3.5-{locale}.pdf`', notes)
            self.assertIn(f'`{player_package.primary_patch_name(locale, "1.3.5")}`', notes)
        self.assertIn('Optional-Updaters/IT-Italiano/README-Updater.txt', notes)
        self.assertIn('45 supported Plus', notes)
        self.assertIn('/blob/1.3.5/source/docs/validation/candidate-1.3.5.md', notes)
        self.assertNotIn('of the same language', notes.replace('\n', ' '))
        self.assertIn('all five published 1.3.4 editions', notes)
        self.assertIn('download/1.3.5/Sacred-Gold-Plus-1.3.5.zip', notes)
        self.assertIn('/1.3.5/images/guide-EN.png', notes)
        self.assertNotIn('{{', notes)
        self.assertNotIn('press SELECT in Options', notes)
        self.assertTrue(notes.rstrip().endswith('Some bugs fixed.'))

    def test_field_changes_belong_to_the_136_package(self):
        notes = prepare.release_notes('1.3.6')
        self.assertTrue(notes.rstrip().endswith('Some bugs fixed.'))
        self.assertIn('255 direct routes from 51 recognized', notes)
        self.assertIn('50 supported Plus', notes)
        self.assertIn('all five published 1.3.5 editions', notes)
        self.assertIn('Olivine Lighthouse', notes)
        self.assertNotIn('Olivine Lighthouse', prepare.release_notes('1.3.5'))
        for locale in pack.MULTILINGUAL_LOCALES:
            with self.subTest(locale=locale):
                words = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.6')
                self.assertIn('1.3.6', words['d:news:1'])
                self.assertIn('34', words['d:news:1'])
                self.assertIn('Surf', words['d:news:1'])

    def test_summary_shortcut_added_to_all_five_137_guides(self):
        editions = ('EN', 'IT', 'FR', 'ES', 'DE')
        load = prepare.reference_docs.load_player_documents
        texts = set()
        for language in editions:
            previous = load(language, combined=True, version='1.3.6')['d:news:10']
            current = load(language, combined=True, version='1.3.7')['d:news:10']
            self.assertTrue(current.startswith(previous + ' '))
            self.assertIn('START', current[len(previous):])
            texts.add(current[len(previous):])
        self.assertEqual(len(texts), len(editions))
        for version in ('1.3.5', '1.3.6', '1.3.7'):
            self.assertEqual('three short Guide pages' in prepare.release_notes(version),
                             version == '1.3.7')

    def test_137_notes_and_guides_distinguish_tms_from_optional_codes(self):
        notes = prepare.release_notes('1.3.7')
        for phrase in ('280 direct routes from 56 recognized', '55 supported Plus',
                       'all five published 1.3.6 editions', 'Olivine Lighthouse', 'reusable TMs',
                       '25 nature codes', 'Cheats/README.txt'):
            self.assertIn(phrase, notes)
        self.assertEqual(notes.split('## Latest update\n')[-1].strip(), 'Bug fixes')
        guide = str(guides.game_text('1.3.7'))
        for phrase in ('Surf', 'compatible', '25 nature codes', 'PID', 'Cheats/README.txt'):
            self.assertIn(phrase, guide)
        for version in ('1.3.5', '1.3.6'):
            self.assertNotIn(version, guide)
            self.assertNotIn('reusable TMs', prepare.release_notes(version))
            self.assertNotIn('25 nature codes', str(guides.game_text(version)))

    def test_137_release_page_describes_the_new_options_and_one_download(self):
        notes = prepare.release_notes('1.3.7')
        for phrase in ('New in 1.3.7', 'Challenge', 'Menu color', 'Move Pokémon',
                       'A to apply', 'Y for help', '20 message frames'):
            self.assertIn(phrase, notes)
        for phrase in ('X to apply', 'NPC smoothing', 'Some bugs fixed.', 'Text and gameplay corrections'):
            self.assertNotIn(phrase, notes)
        self.assertEqual(notes.count('/releases/download/'), 1)
        self.assertIn('/download/1.3.7/Sacred-Gold-Plus-1.3.7.zip', notes)
        for version in ('1.3.5', '1.3.6'):
            previous = prepare.release_notes(version)
            self.assertIn('X to apply', previous)
            self.assertNotIn('New in 1.3.7', previous)
            self.assertNotIn('Challenge', previous)

    def test_notes_reject_extra_maintenance_details_or_an_old_footer(self):
        template = (pack.HERE / 'RELEASE-NOTES-TEMPLATE.md').read_text()
        for bad in ('Some bugs fixed.', 'Extra details.\nBug fixes', 'Bug fixes\nExtra details.'):
            with self.subTest(bad=bad), mock.patch.object(pack, 'HERE', self.root):
                (self.root / 'RELEASE-NOTES-TEMPLATE.md').write_text(
                    template.split('## Latest update')[0] + '## Latest update\n\n' + bad)
                with self.assertRaises(ValueError):
                    prepare.release_notes('1.3.7')

    def test_notes_reject_a_wrong_or_second_player_download(self):
        template = (pack.HERE / 'RELEASE-NOTES-TEMPLATE.md').read_text()
        for bad in (template.replace('{{VERSION}}.zip', '1.3.6.zip'),
                    template.replace('## Download', '## Download\n\n[Other](/releases/download/older.zip)')):
            with mock.patch.object(pack, 'HERE', self.root):
                (self.root / 'RELEASE-NOTES-TEMPLATE.md').write_text(bad)
                with self.assertRaisesRegex(ValueError, 'download'):
                    prepare.release_notes('1.3.7')

    def test_137_two_independent_rules_are_opt_in(self):
        for locale, terms in {
            'EN': ('EVs and IVs', 'TMs and HMs', 'Custom', 'Original', 'HM02', 'Badge'),
            'IT': ('EV e IV', 'MT e MN', 'Custom', 'Originale', 'MN02', 'medaglia'),
            'FR': ('EV et IV', 'CT et CS', 'Perso', 'Original', 'CS02', 'Badge'),
            'ES': ('EV e IV', 'MT y MO', 'A medida', 'Original', 'MO02', 'medalla'),
            'DE': ('FP und DV', 'TM und VM', 'Eigene', 'Original', 'VM02', 'Orden'),
        }.items():
            with self.subTest(locale=locale):
                text = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.7')['d:news:1']
                for term in terms:
                    self.assertIn(term, text)
        for text in (prepare.release_notes('1.3.7'), str(guides.game_text('1.3.7'))):
            for term in ('EVs and IVs', 'TMs and HMs', 'Custom', 'Original'):
                self.assertIn(term, text)

    def test_137_walk_speed_is_session_only_in_current_guides(self):
        for lang, words in {
            'EN': ('Walk speed', 'Normal', 'Hold R', 'Fast', 'each session'),
            'IT': ('Andatura', 'Normale', 'Tieni R', 'Rapida', 'ogni avvio'),
            'FR': ('Vitesse', 'Normale', 'Maintenir R', 'Rapide', 'chaque démarrage'),
            'ES': ('Velocidad', 'Normal', 'Mantén R', 'Rápida', 'al iniciar el juego'),
            'DE': ('Lauftempo', 'Normal', 'R halten', 'Schnell', 'jedem Start'),
        }.items():
            with self.subTest(lang=lang):
                load = prepare.reference_docs.load_player_documents
                current = load(lang, combined=True, version='1.3.7')['d:news:8']
                previous = load(lang, combined=True, version='1.3.6')['d:news:8']
                for word in words:
                    self.assertIn(word, current)
                self.assertNotIn(words[2], previous)
        for text in (prepare.release_notes('1.3.7'), str(guides.game_text('1.3.7'))):
            for word in ('Walk speed', 'Hold R', 'Fast', 'session'):
                self.assertIn(word, text)

    def test_137_setup_and_in_game_options_have_distinct_controls(self):
        from sgp131.rules137.first.first_text import BOTH, TITLE
        setup = {
            'EN': ('New Game', 'before Professor Oak', 'lower left', 'welcome'),
            'IT': ('Nuova partita', 'prima delle domande del Prof. Oak', 'in basso a sinistra', 'saluto'),
            'FR': ('Nouvelle partie', 'avant les questions du Prof. Chen', 'en bas à gauche', 'bienvenue'),
            'ES': ('Nueva partida', 'antes de las preguntas del Prof. Oak', 'abajo a la izquierda', 'bienvenida'),
            'DE': ('Neues Spiel', 'vor Prof. Eichs Fragen', 'unten links', 'Willkommensgruß'),
        }
        labels = {
            'EN': ('Continue', 'press A to apply', 'Yes', 'No', 'Save'),
            'IT': ('Continua', 'premi A per applicare', 'Sì', 'No', 'Salva'),
            'FR': ('Continuer', 'appuyez sur A pour appliquer', 'Oui', 'Non', 'Sauvegardez'),
            'ES': ('Continuar', 'pulsa A para aplicar', 'Sí', 'No', 'Guarda'),
            'DE': ('Fortsetzen', 'übernimmst du mit A', 'Ja', 'Nein', 'Speichere'),
        }
        for locale, (resume, apply, yes, no, save) in labels.items():
            words = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.7')
            with self.subTest(locale=locale, menu='Setup'):
                for key in ('d:news:1', 'd:walk:firstplay'):
                    self.assertIn(TITLE[locale], words[key])
                    self.assertIn(resume, words[key])
                    for term in setup[locale]:
                        self.assertIn(term, words[key])
                    self.assertNotRegex(words[key], r'\bX\b|1\.1\b')
                    self.assertRegex(words[key], rf'\bY\b.*?\bA\b.*?\bB\b.*?\bY\b.*?\bA\b.*?\bB\b.*?{save}')
                self.assertIn(BOTH[locale], words['d:news:1'])
            with self.subTest(locale=locale, menu='Options'):
                options = words['d:news:8']
                self.assertNotRegex(options, r'\bX\b')
                self.assertRegex(options, rf'\bY\b.*?\bA\b.*?{apply}.*?\bB\b.*?\b{yes}\b.*?\b{no}\b.*?\bB\b.*?{save}')
                previous = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.6')
                self.assertRegex(previous['d:news:8'], r'\bX\b')
        guide = str(guides.game_text('1.3.7'))
        self.assertIn(TITLE['EN'], guide)
        self.assertIn('Continue', guide)
        for term in setup['EN']:
            self.assertIn(term, guide)
        self.assertNotRegex(guide, r'\bX\b|Select Confirm')
        self.assertIn('press A to apply', guide)
        for obsolete in ('X asks', 'confirm Apply', 'select Apply', 'below TMs and HMs', 'Game, Plus and Shiny'):
            self.assertNotIn(obsolete, guide)

    def test_137_rendered_news_covers_the_current_menus_and_challenge(self):
        from pypdf import PdfReader
        from sgp131.rules137.first.first_text import TITLE
        for locale, target in self.game['targets'].items():
            target['name'] = f'Sacred Gold Plus 1.3.7 {locale}.nds'
        cfg = prepare.successor('1.3.7', dict(self.game, version='1.3.7'))
        labels = {
            'EN': ('Challenge', 'Hidden Power', 'Menu color', 'Sky blue', 'Red', 'Guide', 'Move Pokémon', 'Pro search'),
            'IT': ('Sfida', 'Introforza', 'Colore menu', 'Azzurro', 'Rosso', 'Guida', 'Sposta Pokémon', 'Ricerca Pro'),
            'FR': ('Défi', 'Puissance Cachée', 'Couleur du menu', 'Bleu ciel', 'Rouge', 'Guide', 'Boîtes', 'Recherche Pro'),
            'ES': ('Desafío', 'Poder Oculto', 'Color del menú', 'Celeste', 'Rojo', 'Guía', 'Cajas', 'Búsqueda Pro'),
            'DE': ('Herausforderung', 'Kraftreserve', 'Menüfarbe', 'Hellblau', 'Rot', 'HILFE', 'Boxen', 'Pro-Suche'),
        }
        for locale, terms in labels.items():
            with self.subTest(locale=locale):
                docs = prepare.reference_docs
                words = docs.load_player_documents(locale, combined=True, version='1.3.7')
                install, news = docs.render_facts(locale, None, None, cfg, self.root / locale, _player_package=True)
                self.assertEqual(prepare.check_pdf(install, cfg), 7)
                first_play = ' '.join(PdfReader(install).pages[4].extract_text().split())
                self.assertIn(docs.FIRST_SETUP_137[locale], first_play)
                self.assertIn(docs.SETUP_ROWS_137[locale], first_play)
                self.assertEqual(prepare.check_pdf(news, cfg), 4)
                content = ' '.join(' '.join(page.extract_text() for page in PdfReader(news).pages).split())
                self.assertIn(docs.FIRST_SETUP_137[locale], content)
                for term in ('SGP v1.3.7', TITLE[locale], '467', '20', 'L/R', *terms):
                    self.assertIn(term, content)
                self.assertIn(terms[0], words['d:news:15'])
                if locale == 'ES':
                    self.assertNotIn('Bolsa', content)
                self.assertNotIn('1.3.6', content)
                self.assertIn('31', words['d:news:1'])
                self.assertIn('0 FP' if locale == 'DE' else '0 EV', words['d:news:1'])
                self.assertIn('40', words['d:news:20'])
                self.assertIn('18', words['d:news:23'])
        guide = str(guides.game_text('1.3.7'))
        for phrase in ('Challenge', 'Hidden Power', 'Safari Zone', 'Menu color', '20 message frames',
                       'Move Pokémon', 'Pro search', 'automatically'):
            self.assertIn(phrase, guide)

    def test_137_return_trip_after_disabling_helpers(self):
        labels = {
            'EN': ('HM02', 'Fly', 'Original', 'Custom'),
            'IT': ('MN02', 'Vola', 'Originale', 'Custom'),
            'FR': ('CS02', 'Vol', 'Original', 'Perso'),
            'ES': ('MO02', 'Vuelo', 'Original', 'A medida'),
            'DE': ('VM02', 'Fliegen', 'Original', 'Eigene'),
        }
        for locale, (disc, fly, original, custom) in labels.items():
            with self.subTest(locale=locale):
                words = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.7')
                self.assertRegex(words['d:news:1'], rf'{disc}.*?\b{fly}\b.*?\b{original}\b.*?\b{custom}\b')
                previous = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.6')
                self.assertNotIn(disc, previous['d:news:1'])
        guide = str(guides.game_text('1.3.7'))
        self.assertRegex(guide, r'HM02.*?\bFly\b.*?\bOriginal\b.*?\bCustom\b')

    def test_137_ev_courses_and_level_only_courses(self):
        terms = {'EN': ('EV course', 'level-only'), 'IT': ('corso EV', 'solo il livello'),
                 'FR': ('entraînement aux EV', 'niveaux'), 'ES': ('curso de EV', 'nivel'),
                 'DE': ('FP-Kurs', 'Level')}
        for locale, details in terms.items():
            with self.subTest(locale=locale):
                words = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.7')
                for term in details:
                    self.assertIn(term, words['d:news:15'])
        guide = str(guides.game_text('1.3.7'))
        self.assertIn('EV course', guide)
        self.assertIn('level-only', guide)

    def test_137_tm07_retry_at_the_bag_limit(self):
        terms = {
            'EN': ('TM07', 'Mahogany Town', 'give one', 'talk to Pryce again'),
            'IT': ('MT07', 'Mogania', 'DAI', 'riparla con Alfredo'),
            'FR': ('CT07', 'Acajou', 'donnez-en un', 'reparlez à Frédo'),
            'ES': ('MT07', 'Pueblo Caoba', 'dale una', 'vuelve a hablar con Fredo'),
            'DE': ('TM07', 'Mahagonia City', 'gib einem Pokémon', 'sprich erneut mit Norbert'),
        }
        for locale, details in terms.items():
            with self.subTest(locale=locale):
                news = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.7')
                for term in ('99', *details):
                    self.assertIn(term, news['d:news:1'])
                    if locale == 'EN':
                        self.assertIn(term, str(guides.game_text('1.3.7')))
                old = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.6')
                self.assertNotIn(details[0], old['d:news:1'])
        self.assertNotIn('TM07', str(guides.game_text('1.3.6')))

    def test_137_route_47_step_order_in_localized_news(self):
        directions = {'EN': ('Route 47', 'Mira', 'right', 'left'),
                      'IT': ('Percorso 47', 'Matilde', 'destra', 'sinistra'),
                      'FR': ('Route 47', 'Mira', 'droite', 'gauche'),
                      'ES': ('Ruta 47', 'Maiza', 'derecha', 'izquierda'),
                      'DE': ('Route 47', 'Orisa', 'rechts', 'links')}
        for locale, (route, partner, right, left) in directions.items():
            with self.subTest(locale=locale):
                news = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.7')
                matches = [line for line in news['d:news:1'].splitlines() if route in line]
                self.assertEqual(len(matches), 1)
                hint = matches[0]
                self.assertIn(partner, hint)
                self.assertIn('Rocket', hint)
                self.assertIn(right, hint)
                self.assertIn(left, hint)
                self.assertLess(hint.index(right), hint.index(left))
                old = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.6')
                self.assertNotIn(route, old['d:news:1'])

    def test_137_news_and_import_warning_in_each_language(self):
        terms = {'EN': ('TM', 'nature'), 'IT': ('MT', 'nature'), 'FR': ('CT', 'natures'),
                 'ES': ('MT', 'naturalezas'), 'DE': ('TM', 'Wesen')}
        for locale, (disc, nature) in terms.items():
            with self.subTest(locale=locale):
                words = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.7')
                for term in ('1.3.7', disc, '25', nature, 'PID', 'Cheats/README.txt'):
                    self.assertIn(term, words['d:news:1'])
                self.assertEqual(words['d:news:33'], words['d:install:9'])
                for key in ('d:news:1', 'd:walk:firstplay'):
                    for term in ('XML', 'Android', 'SHA-256'):
                        self.assertIn(term, words[key])
                self.assertIn('280', words['d:walk:download'])
                self.assertNotIn('1.3.6', ' '.join(words.values()))
                historical = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.6')
                self.assertNotIn('PID', historical['d:news:1'])
                self.assertNotIn('XML', historical['d:walk:firstplay'])

    def test_notes_refuse_hidden_or_missing_filenames(self):
        template = (pack.HERE / 'RELEASE-NOTES-TEMPLATE.md').read_text()
        for bad in ('<language>', 'XX'):
            with self.subTest(bad=bad), mock.patch.object(pack, 'HERE', self.root):
                (self.root / 'RELEASE-NOTES-TEMPLATE.md').write_text(
                    template.replace('-FR.pdf', '-' + bad + '.pdf'))
                with self.assertRaises(ValueError):
                    prepare.release_notes('1.3.5')

    def test_derivation_preserves_old_sources_and_adds_every_134_target_once(self):
        before = pack.config(pack.HERE / 'release-1.3.4.json')
        cfg = prepare.successor('1.3.5', self.game)
        retained = [row for row in before['sources'] if row['id'] == 'clean-us' or row['id'].startswith('plus-')]
        self.assertEqual(cfg['sources'][:-5], retained)
        self.assertEqual(len(retained), 41)
        for route in cfg['routes_by_target'].values():
            self.assertEqual([key for key in route if key.startswith('clean-')], ['clean-us'])
        self.assertEqual(len(cfg['sources']), 46)
        self.assertEqual(sum(map(len, cfg['routes_by_target'].values())), 230)
        player_package._validate_sources(cfg, set(pack.MULTILINGUAL_LOCALES))
        self.assertFalse(cfg['shared_documents'])
        self.assertNotEqual(cfg['status'], before['status'])
        cfg['sources'][-1]['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'pin'):
            player_package._validate_sources(cfg, set(pack.MULTILINGUAL_LOCALES))

    def test_wrong_game_or_missing_target_refused(self):
        for version in ('1.3.4', '9.9.9'):
            with self.assertRaises(ValueError):
                prepare.successor(version, self.game)
        self.game['targets'].pop('FR')
        with self.assertRaisesRegex(ValueError, 'target'):
            prepare.successor('1.3.5', self.game)

    def test_missing_usa_retail_and_existing_output_stop_before_render(self):
        cfg = prepare.successor('1.3.5', self.game)
        with self.assertRaisesRegex(ValueError, 'clean-us'):
            prepare.verify_inputs(cfg, {'clean-us': self.root / 'base'}, preview=False)
        out = self.root / 'old'
        out.mkdir()
        (out / 'keep').write_text('preserve')
        with self.assertRaises(FileExistsError), prepare.staging(out):
            self.fail('entered existing destination')
        self.assertEqual((out / 'keep').read_text(), 'preserve')
        with self.assertRaisesRegex(ValueError, 'interrupted'), prepare.staging(self.root / 'new') as stage:
            (stage / 'unfinished').write_text('partial')
            raise ValueError('interrupted')
        self.assertEqual(list(self.root.iterdir()), [out])

    def test_all_ten_localized_pdfs_reopen_with_the_correct_historical_route_count(self):
        cfg = prepare.successor('1.3.5', self.game)
        for locale in cfg['locales']:
            docs = prepare.reference_docs.render_facts(
                locale, None, None, cfg, self.root / locale, _player_package=True)
            self.assertEqual(len(docs), 2)
            for path in docs:
                self.assertGreater(prepare.check_pdf(path, cfg), 0)
            cfg['targets'][locale]['sha256'] = 'f' * 64
            with self.assertRaisesRegex(ValueError, 'PDF identity'):
                prepare.check_pdf(docs[0], cfg)

    def test_settings_use_one_list_and_select_still_resets_summary_stats(self):
        for locale in pack.MULTILINGUAL_LOCALES:
            old = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.4')
            words = prepare.reference_docs.load_player_documents(locale, combined=True, version='1.3.5')
            self.assertIn('SELECT', old['d:news:3'])
            self.assertIn('L/R', words['d:news:3'])
            self.assertEqual([k for k, v in words.items() if 'SELECT' in v], ['d:news:10'])
            move = {'EN': 'Hidden Power', 'IT': 'Introforza', 'FR': 'Puissance Cachée',
                    'ES': 'Poder Oculto', 'DE': 'Kraftreserve'}[locale]
            self.assertIn(move, words['d:news:12'])
            for n in (1, 3, 7, 10, 12, 15, 28):
                key = f'd:news:{n}'
                self.assertLess(len(words[key]), len(old[key]), (locale, key))
            for limit in ('100', '252', '510'):
                self.assertIn(limit, words['d:news:15'])
            for key in ('d:news:8', 'd:news:18'):
                self.assertNotEqual(words[key], old[key])
        self.assertIn('press SELECT', str(guides.game_text('1.3.4')))
        self.assertNotIn('press SELECT', str(guides.game_text('1.3.5')))
        for phrase in ('SELECT returns', 'L shows EVs', 'R shows IVs', 'seven Trainers'):
            self.assertIn(phrase, str(guides.game_text('1.3.5')))

    def test_new_guide_capture_requires_matching_hash_and_preserves_old_layouts(self):
        from PIL import Image
        shot = self.root / 'guide.png'
        Image.new('RGB', (256, 384), 'white').save(shot)
        digest = pack.digest(shot)
        self.assertEqual(guides.guide_capture('1.3.5', shot, digest), shot.read_bytes())
        self.assertIsNone(guides.guide_capture('1.3.4', None, None))
        for args in (('1.3.5', shot, None), ('1.3.5', None, digest),
                     ('1.3.5', shot, 'a'*64), ('1.3.4', shot, digest)):
            with self.assertRaises(ValueError):
                guides.guide_capture(*args)

    def test_new_zip_reopens_all_230_routes_and_detects_a_changed_asset(self):
        self._round_trip('1.3.5', 230)

    def test_self_contained_package_has_exactly_five_recovery_members(self):
        expected = {'1.3.6': 255, '1.3.7': 280}
        for version in prepare.STAGED[prepare.STAGED.index('1.3.6'):]:
            with self.subTest(version=version), mock.patch.object(self, 'root', self.root / version):
                self.root.mkdir()
                self._round_trip(version, expected[version])

    def _round_trip(self, version, routes_expected):
        # Keep the existing two-decoder fixtures, with additional tiny 1.3.3/4 sources.
        fixture = fixtures.PlayerPackageTests()
        cfg, refs, docs, inputs, _, previous, corrected, dev = fixture.fixture_133(self.root)
        cfg['version'] = version
        paths = json.loads(inputs.read_text())
        cfg['sources'] = [row for row in cfg['sources'] if row['id'] not in prepare.retired_sources(version)]
        for key in prepare.retired_sources(version):
            del paths[key]
            for routes in cfg['routes_by_target'].values():
                routes.remove(key)
        older = prepare.R1[:prepare.R1.index(version)]
        pins = {k: {} for k in older}
        pins[version] = cfg['targets']
        for locale, row in cfg['locales'].items():
            for old_version in older:
                key = f'plus-{old_version}-{locale.lower()}'
                path = self.root / key
                path.write_bytes(key.encode())
                paths[key] = str(path)
                pin = dict(sha256=pack.digest(path), bytes=len(key))
                pins[old_version][locale] = pin
                cfg['sources'].append(dict(id=key, label=key, **pin))
                for routes in cfg['routes_by_target'].values():
                    routes.append(key)
            for doc in row['documents'] + (cfg['shared_documents'] if locale == 'EN' else []):
                path = docs / locale / doc['name']
                doc['name'] = doc['name'].replace('1.3.3', version)
                path.rename(path.with_name(doc['name']))
            row['cheats'] = []
            folder = docs / locale / 'Cheats'
            classic = f'Sacred-Gold-Plus-{version}-{locale}'
            stable = f'Sacred-Gold-Plus-{locale}'
            stem = stable if version == '1.3.7' else classic
            for ext in ('.xml', '.mch', '.txt'):
                path = folder / ('README.txt' if ext == '.txt' else stem + ext)
                path.write_bytes(ext.encode())
                row['cheats'].append(prepare.pin(path))
        player_package._validate_documents(cfg, set(cfg['locales']))
        for locale, row in cfg['locales'].items():
            wrong = (f'Sacred-Gold-Plus-{version}-{locale}' if version == '1.3.7'
                     else f'Sacred-Gold-Plus-{locale}')
            for pin, ext in zip(row['cheats'], ('.xml', '.mch')):
                with mock.patch.dict(pin, name=wrong + ext), self.assertRaisesRegex(
                        ValueError, 'outdated localized Cheats: ' + locale):
                    player_package._validate_documents(cfg, set(cfg['locales']))
        (self.root / 'build-inputs.json').write_text(json.dumps({'files': dev}))
        inputs.write_text(json.dumps(paths))
        package = self.root / 'package'
        real_config = pack.config

        previous_version = older[-1]
        has_recovery = version in ('1.3.6', '1.3.7')

        def config(path):
            if has_recovery and path.name == f'release-{previous_version}.json':
                return dict(sources=cfg['sources'], targets=pins[previous_version])
            return real_config(path)

        def previous_patch(base, locale, primary, delta, *args):
            self.assertEqual(base, previous_version)
            self.assertEqual(delta, b'bridge')
            return primary[:6 + primary[5]] + (f'plus-{base}-' + locale.lower()).encode()

        with (contextlib.redirect_stdout(io.StringIO()), fixture.decoders(self.root, cfg),
              mock.patch.object(player_package, 'previous_game_targets', return_value=previous),
              mock.patch.object(player_package, 'corrected_game_targets', return_value=corrected),
              mock.patch.object(player_package, 'published_targets', side_effect=lambda r, v: pins[v]),
              mock.patch.object(player_package, 'developer_input_pins', return_value=dev),
              mock.patch.object(pack, 'config', side_effect=config),
              mock.patch.object(prepare.recovery, 'difference', return_value=b'bridge') as difference,
              mock.patch.object(prepare.recovery, 'recover', side_effect=previous_patch) as recovery,
              mock.patch.object(prepare.download_inputs, 'HERE', self.root)):
            asset = prepare.package(self.root, cfg, SimpleNamespace(
                inputs=inputs, references=refs, rompatcher=self.root / 'unused'))
            delivery = prepare.download_inputs.load_delivery()
        self.assertEqual(recovery.call_count, 5 if has_recovery else 0)
        self.assertEqual(difference.call_count, recovery.call_count)
        for call in difference.call_args_list:
            base, language, _, _, path, *_ = call.args
            self.assertEqual((base, path.name), (previous_version, f'plus-{previous_version}-{language.lower()}'))
        self.assertEqual(delivery['sha256'], asset['sha256'])
        self.assertEqual(len(delivery['files']), 4)
        path = package / asset['file']
        prepare.audit_archive(path, cfg, asset)
        self.assertEqual(asset['routes'], routes_expected)
        with zipfile.ZipFile(path) as archive:
            primary = dict.fromkeys(pack.MULTILINGUAL_LOCALES, 'clean-us')
            self.assertEqual(json.loads((package / 'verification.json').read_text())['primary_sources'], primary)
            manifest = json.loads(archive.read(f'Sacred Gold Plus {version}/Optional-Updaters/manifest.json'))
            self.assertEqual(manifest['primary_sources'], primary)
            damaged = {name: archive.read(name) for name in archive.namelist()}
        if has_recovery:
            self.assertEqual(len(damaged), {'1.3.6': 341, '1.3.7': 366}[version])
            extra = self.root / 'extra.zip'
            pack.write_zip(extra, {**damaged, f'Sacred Gold Plus {version}/Developer-Recovery/unused.txt': b'bad'})
            with self.assertRaisesRegex(ValueError, 'layout'):
                prepare.audit_archive(extra, cfg, dict(asset, **prepare.pin(extra), members=len(damaged) + 1))
        damaged[f'Sacred Gold Plus {version}/SHA256SUMS'] = b'wrong checksums'
        other = self.root / 'damaged.zip'
        pack.write_zip(other, damaged)
        with self.assertRaisesRegex(ValueError, 'checksum'):
            prepare.audit_archive(other, cfg, dict(asset, **prepare.pin(other)))
        with zipfile.ZipFile(path, 'a') as archive:
            archive.writestr('unexpected.nds', b'bad')
        with self.assertRaises(ValueError):
            prepare.audit_archive(path, cfg, asset)
        asset.update(bytes=path.stat().st_size, sha256=pack.digest(path))
        with self.assertRaises(ValueError):
            prepare.audit_archive(path, cfg, asset)
