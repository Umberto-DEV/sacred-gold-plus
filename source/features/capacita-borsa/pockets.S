.syntax unified
.arch armv5te
.thumb
.text

@ Two leaf functions. r0 is the first slot and r1 is the count. The
@ existing callers ignore the return value. Never call out with a partial
@ change. Every path to the native implementation restores its original SP.
.global compact
.thumb_func
compact:
    cmp r1, #1
    bls .Ldone
    cmp r1, #252
    bhi .Lcompact_old
    movs r2, #3
    tst r0, r2
    bne .Lcompact_old
    push {r4, r5, r6, r7}
    movs r2, r0
    movs r3, r1
    movs r4, #0              @ first empty slot
    movs r5, #0              @ last occupied slot
.Lcheck:
    ldr r6, [r2]
    cmp r6, #0
    bne .Loccupied
    cmp r4, #0
    bne .Lnext
    movs r4, r2
    b .Lnext
.Loccupied:
    @ A spent slot may still carry an ID. Native swaps preserve those
    @ bytes in a particular order. Defer the whole operation in that case.
    lsrs r7, r6, #16
    beq .Lunusual
    lsls r7, r6, #16
    beq .Lunusual
    movs r5, r2
.Lnext:
    adds r2, #4
    subs r3, #1
    bne .Lcheck
    cmp r4, #0
    beq .Lreturn
    cmp r4, r5
    bhs .Lreturn
    @ Move live words down, in order, never reading past the last one.
    movs r2, r4
.Lmove:
    adds r2, #4
    ldr r6, [r2]
    cmp r6, #0
    beq .Lskip
    str r6, [r4]
    adds r4, #4
.Lskip:
    cmp r2, r5
    blo .Lmove
    movs r6, #0
.Lzero:
    str r6, [r4]
    adds r4, #4
    cmp r4, r5
    bls .Lzero
.Lreturn:
    pop {r4, r5, r6, r7}
.Ldone:
    bx lr
.Lunusual:
    pop {r4, r5, r6, r7}
.Lcompact_old:
    ldr r3, .Lcompact
    bx r3

@ Only Bag_AddItem calls this entry, after adding a TM/HM or Berry.
@ If live slots are contiguous, native sorting can never exchange one
@ with an empty slot after the prefix. Skip only a fully zeroed suffix.
.global sort
.thumb_func
sort:
    cmp r1, #1
    bls .Ldone
    cmp r1, #66
    beq .Lknown
    cmp r1, #102
    bne .Lsort_old
.Lknown:
    movs r2, #3
    tst r0, r2
    bne .Lsort_old
    push {r4, r5, r6, r7}
    movs r2, r0
    movs r3, r1
    movs r4, #0              @ previous ID
    movs r5, #0              @ live prefix length
    movs r6, #0              @ inversion seen
.Lscan:
    ldrh r7, [r2, #2]
    cmp r7, #0
    beq .Ltail
    ldrh r7, [r2]
    cmp r7, #0
    beq .Lfull
    cmp r7, r4
    bhs .Lordered
    movs r6, #1
.Lordered:
    movs r4, r7
    adds r5, #1
    adds r2, #4
    subs r3, #1
    bne .Lscan
    b .Lfinish
.Ltail:
    ldr r7, [r2]
    cmp r7, #0
    bne .Lfull
    adds r2, #4
    subs r3, #1
    bne .Ltail
.Lfinish:
    cmp r6, #0
    beq .Lreturn
    movs r1, r5
.Lfull:
    pop {r4, r5, r6, r7}
.Lsort_old:
    ldr r3, .Lsort
    bx r3

.balign 4
.Lcompact: .word 0x020785a1
.Lsort:    .word 0x020785ed
