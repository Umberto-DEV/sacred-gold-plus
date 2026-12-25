.syntax unified
.arch armv5te
.thumb
.text
@ Trial only, linked at 023cde40. All destinations below are checked by
@ menu_reads.py against the exact 1.3.5 readers and the resident UI image.

@ The member() entry in map_index.S already saved its return address in
@ r7 and checked FS_OpenFile. Resolve a path in constant time. A zero
@ table entry or an out-of-range index takes the original six-read path.
.global lookup
.thumb_func
lookup:
    ldr r0, .Lpath0
    subs r0, r0, r4
    movs r1, #7
    tst r0, r1
    bne .Lslow
    lsrs r0, r0, #3
    cmp r0, #163
    bhi .Lslow
    ldr r1, [sp, #56]       @ FSFile at sp+24, own_id at +32
    subs r1, #129
    cmp r1, r0
    bne .Lslow
    ldr r3, .Ltable
    lsls r1, r0, #1
    ldrh r6, [r3, r1]
    cmp r6, #44
    blo .Lslow
    movs r1, r6
    subs r1, #44
    lsrs r1, r1, #3
    cmp r5, r1
    bhs .Lslow
    cmp r0, #103
    beq .Ldirect
    cmp r0, #108
    beq .Ldirect
    ldr r3, .Lseek_pair
    bx r3
.Lslow:
    ldr r3, .Lsix
    bx r3
.Ldirect:
    movs r1, r5
    bl .Loffsets
    str r0, [sp, #16]
    str r1, [sp, #12]
    movs r2, r6
    bx r7

@ Input r0 = archive, r1 = verified member. Output r0 = start, r1 = end.
.thumb_func
.Loffsets:
    cmp r0, #108
    beq .Lfixed
    ldr r2, .Lmodels
    lsls r1, r1, #1
    ldrh r0, [r2, r1]
    adds r1, #2
    ldrh r1, [r2, r1]
    lsls r0, r0, #2
    lsls r1, r1, #2
    bx lr
.Lfixed:
    movs r0, #24
    muls r0, r1
    movs r1, r0
    adds r1, #24
    bx lr

@ NARC_New, immediately after FS_OpenFile. The host checks BTAF=16,
@ BTNF=16 or 20 and GMIF=44+8*count or 48+8*count for every admitted ID.
@ Preserve the position after the last original BTNF size read.
.global opened
.thumb_func
opened:
    cmp r0, #0
    beq .Lnew_slow
    cmp r5, #163
    bhi .Lnew_slow
    ldr r1, [r4, #32]
    subs r1, #129
    cmp r1, r5
    bne .Lnew_slow
    ldr r0, .Ltable
    lsls r1, r5, #1
    ldrh r3, [r0, r1]
    cmp r3, #44
    blo .Lnew_slow
    push {r3, r5}
    movs r1, r3
    subs r1, #44
    lsrs r1, r1, #3
    lsls r1, r1, #3
    adds r1, #36
    movs r0, r4
    movs r2, #0
    ldr r3, .Lseek
    blx r3
    pop {r3, r5}
    cmp r0, #0
    beq .Lnew_slow
    movs r1, #16
    str r1, [r4, #72]
    str r3, [r4, #76]
    subs r3, #44
    lsrs r3, r3, #3
    movs r1, #80
    strh r3, [r4, r1]
    ldr r3, .Lnew_done
    bx r3
.Lnew_slow:
    movs r0, r4
    movs r1, #12
    ldr r3, .Lnew_resume
    bx r3

@ Open handles. The caller has already checked the member and sought
@ to its directory entry. Preserve the final cursor even for size-only.
.global pair
.thumb_func
pair:
    ldr r3, [r5, #32]         @ FSFile.prop.file.own_id
    cmp r3, #232
    beq .Lmodel
    cmp r3, #237
    bne .Lold_pair
    cmp r4, #222
    bhs .Lold_pair
    b .Lshape
.Lmodel:
    cmp r4, #169
    bhs .Lold_pair
.Lshape:
    ldr r3, [r5, #44]       @ the native seek to this pair must have succeeded
    ldr r2, [r5, #36]
    subs r3, r3, r2
    lsls r2, r4, #3
    adds r2, #28
    cmp r3, r2
    bne .Lold_pair
    ldr r3, [r5, #72]
    cmp r3, #16
    bne .Lold_pair
    ldr r3, [r5, #32]
    subs r3, #129
    lsls r3, r3, #1
    ldr r2, .Ltable
    ldrh r3, [r2, r3]
    ldr r2, [r5, #76]
    cmp r3, r2
    bne .Lold_pair
    push {r1, lr}
    lsls r1, r4, #3
    adds r1, #36
    movs r2, #0
    ldr r3, .Lseek
    blx r3
    cmp r0, #0
    beq .Lrestore_pair
    ldr r0, [r5, #32]
    subs r0, #129
    movs r1, r4
    bl .Loffsets
    ldr r2, [sp]
    stmia r2!, {r0, r1}
    movs r0, #8
    pop {r1, pc}
.Lrestore_pair:
    pop {r1, r3}
    mov lr, r3
.Lold_pair:
    movs r0, r5
    movs r2, #8
    ldr r3, .Lpair_read
    bx r3

@ Only the lazy font reader calls this hook. Scope to the original
@ immutable file span and one whole 16x16 2bpp glyph. Never retain the
@ caller's pointer, the heap handle, expanded pixels or palette data.
.global glyph
.thumb_func
glyph:
    cmp r2, #64
    bne .Lordinary
    cmp r1, #0
    beq .Lordinary
    push {r3, r4, r5, r6, r7, lr}
    movs r4, r0
    movs r5, r1
    movs r6, r3
    movs r2, #3
    tst r6, r2
    bne .Loriginal
    ldr r0, [r4, #32]
    cmp r0, #145
    bne .Loriginal
    ldr r3, .Lfonts
    ldr r0, [r3]
    ldr r1, [r4, #36]
    cmp r0, r1
    bne .Loriginal
    ldr r2, [r3, #4]
    ldr r1, [r4, #40]
    cmp r2, r1
    bne .Loriginal
    subs r2, r2, r0
    subs r2, #64
    cmp r5, r2
    bhi .Loriginal
    @ Mix the low glyph number with the next nibble. A slot contains a
    @ full byte-offset tag and 64 bytes, always checked before use.
    lsrs r0, r5, #6
    lsrs r1, r0, #4
    eors r0, r1
    movs r2, #15
    ands r0, r2
    movs r2, #68
    muls r0, r2
    ldr r7, .Lcache
    adds r7, r7, r0
    adr r3, .Lclaim
    blx r3
    cmp r1, r0
    beq .Loriginal            @ a simultaneous reader owns this line
    cmp r1, r5
    bne .Lmiss
    movs r0, r4
    movs r1, r5
    adds r1, #64
    movs r2, #0
    ldr r3, .Lseek
    blx r3
    cmp r0, #0
    beq .Ldiscard
    adds r0, r7, #4
    movs r1, r6
    b .Lcopy
.Lmiss:
    movs r0, r4
    movs r1, r5
    movs r2, #0
    ldr r3, .Lseek
    blx r3
    cmp r0, #0
    beq .Ldiscard
    movs r0, r4
    movs r1, r6
    movs r2, #64
    ldr r3, .Lread
    blx r3
    cmp r0, #64
    bne .Ldiscard
    movs r0, r6
    adds r1, r7, #4
.Lcopy:
    movs r2, #16
.Lword:
    ldmia r0!, {r3}
    stmia r1!, {r3}
    subs r2, #1
    bne .Lword
    str r5, [r7]              @ publish only a complete line
    movs r0, #64
    pop {r3, r4, r5, r6, r7, pc}
.Ldiscard:
    movs r0, #0
    str r0, [r7]
.Loriginal:
    movs r0, r4
    movs r1, r5
    movs r2, #64
    pop {r3, r4, r5, r6, r7}
    mov ip, r3
    pop {r3}
    mov lr, r3
    mov r3, ip
.Lordinary:
    push {r3}
    ldr r3, .Labsolute
    mov ip, r3
    pop {r3}
    bx ip

.balign 4
.arm
.Lclaim:
    mvn r0, #0
    swp r1, r0, [r7]          @ one attempt, no spinning or IRQ mask
    bx lr
.thumb
.balign 4
.Lpath0:      .word 0x0210f1f0
.Ltable:      .word 0x023ce100
.Lmodels:     .word 0x023ce248
.Lfonts:      .word 0x023ce39c
.Lcache:      .word 0x023ce3a4
.Lsix:        .word 0x02007439
.Lseek_pair:  .word 0x02007379
.Lnew_resume: .word 0x020076b1
.Lnew_done:   .word 0x02007705
.Lpair_read:  .word 0x020074a1
.Lseek:       .word 0x020d83dc
.Lread:       .word 0x020d83cc
.Labsolute:   .word 0x0200787d
.org 0x2c0
