#ifndef OPZIONI_HG_FEEDBACK_H
#define OPZIONI_HG_FEEDBACK_H

/* Include after SettingsResult. The scene Main calls this outside its
 * owner transaction, with the result of an accepted action or commit. */
#ifndef OPZIONI_HG_PLAY_SE
#define OPZIONI_HG_PLAY_SE(id) ((void)((int (*)(unsigned short))0x0200604Du)(id))
#endif

static inline void opzioni_hg_feedback(SettingsResult result)
{
    unsigned short sequence;
    switch (result) {
    case SETTINGS_CHANGED:
        sequence = 1500u;
        break;
    case SETTINGS_CLOSE_DISCARD:
        sequence = 2368u;
        break;
    case SETTINGS_CLOSE_APPLIED:
        sequence = 1562u;
        break;
    default:
        return;
    }
    OPZIONI_HG_PLAY_SE(sequence);
}

#endif
