#ifndef SGP_FIRST_TEXT_H
#define SGP_FIRST_TEXT_H

/* The first 13 bytes give the choice ranges, one per row plus the end.
 * A pad byte aligns the following little-endian 16-bit text offsets. */
#ifndef FIRST_TEXT_DATA
#define FIRST_TEXT_DATA ((const unsigned char *)0x023D7500u)
#endif
enum {
    FIRST_TITLE = 0, FIRST_VERSION = 1, FIRST_ROWS = 12, FIRST_WORDS = 79,
    FIRST_DATA = 14 + 2 * FIRST_WORDS, FIRST_CAPACITY = 1472
};

static unsigned first_label(unsigned id) {
    return id < FIRST_ROWS ? 2 + id : FIRST_WORDS;
}

static unsigned first_hint(unsigned id, unsigned pending) {
    if (pending) return pending <= 4 ? 25 + pending : FIRST_WORDS;
    return id < FIRST_ROWS ? 14 + id : FIRST_WORDS;
}

static unsigned first_choice(unsigned id, unsigned val) {
    if (id >= FIRST_ROWS) return FIRST_WORDS;
    unsigned start = FIRST_TEXT_DATA[id], end = FIRST_TEXT_DATA[id + 1];
    if (start < 30 || start >= end || end > FIRST_WORDS || val >= end - start)
        return FIRST_WORDS;
    return start + val;
}

/* max includes the terminator. Return the length without it, or zero. */
static unsigned first_read(unsigned index, u16 *out, unsigned max) {
    if (index >= FIRST_WORDS || !out) return 0;
    const unsigned char *p = FIRST_TEXT_DATA + 14 + 2 * index;
    unsigned off = p[0] | p[1] << 8;
    if (off < FIRST_DATA) return 0;
    for (unsigned n = 0; n < max && off < FIRST_CAPACITY; ++n) {
        unsigned code = FIRST_TEXT_DATA[off++];
        if (!code) {
            out[n] = 0xffff;
            return n;
        }
        if (code > 253) return 0;
        out[n] = 256 + code;
    }
    return 0;
}

#endif
