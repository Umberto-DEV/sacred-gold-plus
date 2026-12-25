.syntax unified
.arch armv5te
.thumb
.text

@ Two leaf routines for the same three sites as the original pockets trial.
@ Each slot is a little-endian word: low ID, high quantity. Validate before
@ moving any word. Native tail calls see the original LR and stack.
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
    lsls r3, r1, #2
    adds r3, r0, r3
    movs r4, #0             @ first empty slot
    movs r5, #0             @ just past the last nonzero word
.Lcheck:
    ldmia r2!, {r6}
    cmp r6, #0
    beq .Lhole
    lsls r7, r6, #16
    beq .Lunusual
    lsrs r7, r6, #16
    beq .Lspent
.Lnonzero:
    movs r5, r2
.Lnext:
    cmp r2, r3
    blo .Lcheck
    cmp r4, #0
    beq .Lreturn
    movs r2, r4
    ldmia r2!, {r7}
    cmp r2, r5
    bhi .Lreturn
    beq .Lclear
.Lmove:
    ldmia r2!, {r6}
    cmp r6, #0
    beq .Lskip
    stmia r4!, {r6}
.Lskip:
    cmp r2, r5
    blo .Lmove
.Lclear:
    movs r6, #0
.Lzero:
    stmia r4!, {r6}
    cmp r4, r5
    blo .Lzero
    cmp r7, #0
    beq .Lreturn
    subs r3, #4
    str r7, [r3]
.Lreturn:
    pop {r4, r5, r6, r7}
.Ldone:
    bx lr
@ Native swaps push the first empty word to the very last slot.
@ Keep its residual ID only if every other empty word is all zero.
.Lspent:
    cmp r4, #0
    bne .Lunusual
    cmp r2, r3
    beq .Lreturn
    subs r4, r2, #4
    b .Lnonzero
.Lhole:
    cmp r4, #0
    bne .Lnext
    subs r4, r2, #4
    b .Lnext
.Lunusual:
    pop {r4, r5, r6, r7}
.Lcompact_old:
    ldr r3, .Lcompact
    bx r3

@ Bag_AddItem merges into a stack or fills the first empty slot. An
@ appended TM/HM or Berry typically leaves a strictly increasing prefix
@ and only the final live slot misplaced. A duplicate in the prefix can
@ make native swaps unstable, so never use insertion in that case.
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
    movs r4, #0             @ previous ID
    movs r5, #0             @ first non-increasing pair's right slot
    movs r6, #0             @ any strictly descending pair
.Lscan:
    ldrh r7, [r2, #2]
    cmp r7, #0
    beq .Ltail
    ldrh r7, [r2]
    cmp r7, #0
    beq .Lfull
    cmp r7, r4
    bhi .Lordered
    beq .Lequal
    movs r6, #1
.Lequal:
    cmp r5, #0
    bne .Lordered
    movs r5, r2
.Lordered:
    movs r4, r7
    adds r2, #4
    subs r3, #1
    bne .Lscan
    b .Lfinish
.Ltail:
    mov ip, r2
.Lempty:
    ldmia r2!, {r7}
    cmp r7, #0
    bne .Lfull
    subs r3, #1
    bne .Lempty
    mov r2, ip
.Lfinish:
    cmp r6, #0
    beq .Lreturn
    subs r2, #4
    cmp r5, r2
    bne .Lprefix
    ldr r5, [r2]            @ keep both halves of the incoming stack
.Lshift:
    subs r2, #4
    ldrh r7, [r2]
    cmp r7, r4
    bls .Lplace
    ldr r7, [r2]
    str r7, [r2, #4]
    cmp r2, r0
    bhi .Lshift
    str r5, [r2]
    b .Lreturn
.Lplace:
    str r5, [r2, #4]
    b .Lreturn
.Lprefix:
    subs r1, r2, r0
    lsrs r1, r1, #2
    adds r1, #1             @ skip only the proven all-zero suffix
.Lfull:
    pop {r4, r5, r6, r7}
.Lsort_old:
    ldr r3, .Lsort
    bx r3

.balign 4
.Lcompact: .word 0x020785a1
.Lsort:    .word 0x020785ed
