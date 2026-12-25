.syntax unified
.arch armv5te
.thumb
.text
@ Offsets in .text are relative to 0x02007350. Only the six marked
@ ranges replace instructions. File open, payload seek/read, allocation
@ and the caller-specific epilogues stay in their original positions.
.macro seek
    add r0, sp, #24
    movs r2, #0
    ldr r3, .Lseek
    blx r3
.endm
.macro read offset, count
    add r0, sp, #24
    add r1, sp, #\offset
    movs r2, #\count
    ldr r3, .Lread
    blx r3
.endm
.org 0x002
.global into_buffer
.thumb_func
into_buffer:
    bl member
    b .Lbuffer_resume
@ r4 = path in the resident path table, r5 = member, r0 = open status.
@ All callers saved r4-r7. The SDK preserves r7 across calls.
.thumb_func
member:
    mov r7, lr
    cmp r0, #0
    beq .Lnative_jump
    adr r3, .Lmaps
    movs r2, #8
.Lfind:
    ldr r1, [r3]
    cmp r1, r4
    beq .Lknown
    adds r3, #8
    subs r2, #1
    bne .Lfind
.Lnative_jump:
    b .Lnative
.Lknown:
    ldrh r1, [r3, #4]
    cmp r5, r1
    bhs .Lnative_jump
    ldrh r6, [r3, #6]
    lsls r1, r5, #3
    adds r1, #28
    seek
    cmp r0, #0
    beq .Lnative_jump
    read 12, 8
    cmp r0, #8
    bne .Lretry
    ldr r0, [sp, #12]
    ldr r1, [sp, #16]
    str r0, [sp, #16]
    str r1, [sp, #12]
    movs r2, r6
    bx r7
.Lretry:
    movs r0, #0
    str r0, [sp, #12]
    str r0, [sp, #16]
    b .Lnative
@ On an incomplete pair read, restore the requested position and retry
@ the original two four-byte reads. The caller has already checked r4.
.Ltwo_reads:
    ldr r2, [r5, #72]
    lsls r1, r4, #3
    adds r1, r2, r1
    adds r1, #12
    movs r0, r5
    movs r2, #0
    ldr r3, .Lseek
    blx r3
    movs r0, r5
    add r1, sp, #8
    movs r2, #4
    ldr r3, .Lread
    blx r3
    movs r0, r5
    add r1, sp, #12
    movs r2, #4
    ldr r3, .Lread
    blx r3
    pop {r3, pc}
.org 0x080
.Lbuffer_resume:
.org 0xe2
.global allocating
.thumb_func
allocating:
    bl member
    b .Lalloc_resume
@ Native six-read fallback, including the original signed bounds check.
.Lnative:
    movs r1, #12
    seek
    read 20, 2
    ldr r4, [sp, #20]
    adds r1, r4, #4
    seek
    read 20, 4
    read 8, 2
    add r0, sp, #8
    ldrh r0, [r0]
    cmp r0, r5
    bgt .Lvalid
    ldr r3, .Lassert
    blx r3
.Lvalid:
    ldr r0, [sp, #20]
    adds r6, r4, r0
    adds r1, r6, #4
    seek
    read 20, 4
    adds r4, #12
    lsls r1, r5, #3
    adds r1, r4, r1
    seek
    b .Lpair
@ The open archive API has already sought to this member's two offsets.
.thumb_func
pair_read:
    push {r3, lr}
    ldr r3, .Lread
    blx r3
    cmp r0, #8
    beq .Lok
    b .Ltwo_reads
.Lok:
    pop {r3, pc}
.org 0x160
.Lalloc_resume:
.org 0x292
.global size_only
.thumb_func
size_only:
    sub sp, #8
    ldr r1, .Lpaths
    lsls r4, r4, #2
    ldr r4, [r1, r4]
    bl member
    add sp, #8
    b .Lsize_resume
.Lpair:
    read 16, 4
    read 12, 4
    ldr r2, [sp, #20]
    adds r2, r6, r2
    bx r7
.balign 4
.Lseek:   .word 0x020d83dc
.Lread:   .word 0x020d83cc
.Lassert: .word 0x0202551d
.Lpaths:  .word 0x0210f210
.Lmaps:
    .word 0x0210f190
    .hword 965, 0x1e58
    .word 0x0210f0f0
    .hword 491, 0x0f88
    .word 0x0210f0c8
    .hword 142, 0x049c
    .word 0x0210ecd8
    .hword 18, 0x00bc
    .word 0x0210f180
    .hword 78, 0x029c
    .word 0x0210f160
    .hword 801, 0x1938
    .word 0x0210f168
    .hword 516, 0x1050
    .word 0x0210eff8
    .hword 59, 0x0204
.org 0x310
.Lsize_resume:


@ Existing handles use a different stack layout, with end below start.
@ Restore that order and the original cursor position for all three APIs.
.macro open_pair
    movs r0, r5
    add r1, sp, #0
    movs r2, #8
    bl pair_read
    ldr r0, [sp]
    ldr r1, [sp, #4]
    str r0, [sp, #4]
    str r1, [sp]
    nop
.endm
.org 0x3f2
    open_pair
.org 0x462
    open_pair
.org 0x4bc
    open_pair
