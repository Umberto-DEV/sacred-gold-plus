"""Extend the tested HG Options controller with inline Pro search controls."""
from pathlib import Path
from runpy import run_path

from sgp131.rules137.settings.variant import patch


_BASE = Path(__file__).with_name('controller.py')

METHOD_HELP = {
    'IT': ('Erba, grotta, Surf o una canna.', 'Le specie dipendono dal metodo.'),
    'EN': ('Grass, cave, Surf, or a rod.', 'Available species vary by method.'),
    'FR': ('Herbe, grotte, Surf ou canne.', 'Chaque méthode a ses espèces.'),
    'ES': ('Hierba, cueva, Surf o una caña.', 'Las especies dependen del método.'),
    'DE': ('Gras, Höhle, Surfer oder Angel.', 'Die Methode bestimmt die Arten.'),
}

_HELP = """
/* Virtual help row only. It is never assigned to the controller cursor. */
enum { HG_HELP_METHOD=23 };

static unsigned hg_help_row(const SettingsState *s) {
    if(s->info_origin!=SETTINGS_SEARCH) return s->row;
    if(s->search_row==SETTINGS_SEARCH_TARGET) return SETTINGS_TARGET;
    if(s->search_row==SETTINGS_SEARCH_METHOD) return HG_HELP_METHOD;
    return SETTINGS_SEARCH_PRO;
}

"""

_SEARCH_ARROWS = """
    if (s->search_row == SETTINGS_SEARCH_TARGET &&
        (key == SETTINGS_LEFT || key == SETTINGS_RIGHT)) {
        if (!settings_row_enabled(s, SETTINGS_TARGET)) return SETTINGS_NOOP;
        return change_target(s, key == SETTINGS_LEFT ? -1 : 1);
    }
    if (s->search_row == SETTINGS_SEARCH_PREPARE && key == SETTINGS_RIGHT)
        key = SETTINGS_A;
"""

_REPEAT = """
    if (!(new_keys & (KNOWN|SETTINGS_KEYS_CANCELLED))) {
        keys = cancel_opposites(repeated_keys & DIRECTIONS);
        /* Opening/queueing is an edge action. Holding Right across the return
         * from Prepare must not open the search panel again. */
        if ((s->view == SETTINGS_ROOT && s->row == SETTINGS_SEARCH_PRO) ||
            (s->view == SETTINGS_SEARCH && s->search_row == SETTINGS_SEARCH_PREPARE))
            keys &= ~SETTINGS_RIGHT;
    }
"""


def controller():
    body = run_path(str(_BASE))['controller']()
    return patch(body,
        ('static SettingsResult step_search(SettingsState *s, unsigned key) {',
         '''static SettingsResult change_target(SettingsState *s,int delta);
static SettingsResult step_search(SettingsState *s, unsigned key) {'''),
        ('''    if (key != SETTINGS_A) return SETTINGS_NOOP;
    if (s->search_row == SETTINGS_SEARCH_TARGET) {''',
         _SEARCH_ARROWS+'''    if (key != SETTINGS_A) return SETTINGS_NOOP;
    if (s->search_row == SETTINGS_SEARCH_TARGET) {'''),
        ('static unsigned hg_pages(const SettingsState *s);',
         _HELP+'static unsigned hg_pages(const SettingsState *s);'),
        ('''    if (!(new_keys & (KNOWN|SETTINGS_KEYS_CANCELLED)))
        keys = cancel_opposites(repeated_keys & DIRECTIONS);''',
         _REPEAT.rstrip()))
