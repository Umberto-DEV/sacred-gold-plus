#ifndef SGP_RULES_NATIVE_H
#define SGP_RULES_NATIVE_H

/* Same state and typed entry points as training-native/runtime.c and game_rules.c. */
#define TRAINING ((const TrainingState *)0x023D3000u)
#define VALIDATE ((__typeof__(&sgp_train_job_validate))0x023D0325u)
#define MASK ((unsigned (*)(void))0x023CA601u)
#define TAKE ((int (*)(void *, u16, u16, u32))0x02078435u)

_Static_assert(__builtin_offsetof(TrainingState, journal.jobs) == 80, "job ABI");
_Static_assert(__builtin_offsetof(TrainingState, request) == 256, "preview ABI");
#endif
