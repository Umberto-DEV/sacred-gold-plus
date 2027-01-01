#ifndef RULE_MENU_H
#define RULE_MENU_H

/* One value per owning scene. Set entry=draft, row=0 (EV/IV) or 5 (TM/HM).
 * Callers handle key mapping, release, repeat, sounds, presentation and commit. */
typedef struct { unsigned char draft, entry, row, starter_open; } RulesPanel;
enum { RULE_NOOP, RULE_REDRAW, RULE_ACCEPT, RULE_CANCEL };
unsigned rules_panel_step(RulesPanel *, unsigned keys);
void rules_panel_draw(const RulesPanel *, void *window, void *string);
unsigned rules_text(unsigned id, unsigned short *out, unsigned capacity);
unsigned game_rules_read(void);
int game_rules_main(void *manager, unsigned *state);

#endif
