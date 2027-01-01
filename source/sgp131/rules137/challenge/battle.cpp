// The hooks and the inline Thumb branch to leave use unmangled C symbols.
// Share the implementation so each build can check the final linked bytes.
extern "C" {
#include "battle.c"
}

static_assert(sizeof(U) == 4 && sizeof(void *) == 4, "ARM9 word size");
static_assert(sizeof(Party) == 8, "party header");
static_assert(__builtin_offsetof(Start, teams) == 4, "battle setup teams");
static_assert(__builtin_offsetof(Anchors, slot) == 4, "HP anchor table");
