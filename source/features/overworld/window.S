.syntax unified
.cpu arm946e-s
.thumb
.text
.balign 4

@ Two in-place routines in overlay 1. Only the first 84 and last 52
@ bytes are installed. The gap retains its original code.
@ A completed step has already shifted the slots. Invert the live
@ slot's row bit at +0xac to recover the resident pair of rows.
.global commit_position
.thumb_func
commit_position:
    push {r4-r6,lr}
    adds r3,r2,#0
    adds r3,#0xac
    ldrb r3,[r3]
    movs r5,#3
    eors r5,r3
    b .Lpos
.global initial_position
.thumb_func
initial_position:
    push {r4-r6,lr}
    movs r5,#2
.Lpos:
    adds r4,r2,#0
    adds r4,#0xa4
    ldr r2,[r4,#40]
    bl . + (0x021f5a28 - 0x021f5f7c)
    str r0,[r4,#4]
    ldr r1,[r4,#40]
    adds r2,r5,#0
    bl .Lband
    strb r0,[r4,#9]
    bl . + (0x021f5a54 - 0x021f5f8c)
    strb r0,[r4,#8]
    ldr r0,[r4,#4]
    ldr r1,[r4,#32]
    ldr r2,[r4,#40]
    bl . + (0x021f5a30 - 0x021f5f98)
    str r0,[r4]
    pop {r4-r6,pc}

@ Preview the next tile, with direction in r6 and the loader in r5.
@ Tag the previous quadrant with -4 for north or +4 for south.
@ Both tags preserve its row bit. Within rows 16 and 17 keep that
@ bit, even on a reversal or a step across a column boundary.
.global preview
.thumb_func
preview:
    adds r2,r5,#0
    adds r2,#0xad
    ldrb r2,[r2]
    cmp r6,#4
    bne .Lcheck_south
    subs r2,#4
    b .Lband
.Lcheck_south:
    cmp r6,#2
    bne .Levaluate
    adds r2,#4
.Levaluate:
    b .Lband
.org 84,0
@ Ordinary lookups and initial placement use the native split at 16.
@ Only a step from 18 to 17 looks ahead north. Going south, switch
@ on entering row 16. X still uses bit 4 of the linear tile index.
.org 0x3c4,0
.global quadrant
.thumb_func
quadrant:
    movs r2,#2
.Lband:
    push {r4-r6,lr}
    adds r4,r0,#0
    adds r5,r2,#0
    .hword 0xf6fc,0xec38    @ BLX _u32_div_f at 0x020f2ba4 from 0x021f6330
    lsls r4,r4,#27
    lsrs r4,r4,#31
    movs r1,#31
    ands r0,r1
    cmp r0,#16
    blo .Lreturn
    cmp r0,#18
    bhs .Lsouth
    cmp r0,#17
    bne .Lrow16
    cmp r5,#0
    blt .Lreturn
    b .Lresident
.Lrow16:
    cmp r5,#4
    bge .Lsouth
.Lresident:
    lsls r5,r5,#30
    bpl .Lreturn
.Lsouth:
    adds r4,#2
.Lreturn:
    adds r0,r4,#0
    pop {r4-r6,pc}
.org 0x3f8,0
