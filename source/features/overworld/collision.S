.syntax unified
.cpu arm946e-s
.thumb
.text
.balign 4

@ The model task points to slot+0x10 and the collision task to slot+0x14.
@ In both cases slot+0x2c holds the request direction. A change of player
@ facing while the load is pending must not change its transfer policy.
@ Only direction 4 (north) gets the longer subsequent reads.
.global next_chunk
.thumb_func
next_chunk:
    ldr r0,[r4,#36]
    ldrb r0,[r0,#28]
    cmp r0,#4
    bne .Lnative
    movs r0,#21
    b .Lsize
.Lnative:
    movs r0,#16
.Lsize:
    lsls r0,r0,#9
    bx lr

@ State 2 has just set r0 to 3. Preserve the original return to the
@ caller unless loading north, where state 3 runs in this dispatch.
.global after_bind
.thumb_func
after_bind:
    strb r0,[r4,#24]
    ldr r0,[r4,#36]
    ldrb r0,[r0,#28]
    cmp r0,#4
    beq .Lcontinue
    pop {r4-r6,pc}
.Lcontinue:
    bx lr

@ Other directions enter the original header routine directly.
@ For north, read all 16 bytes, skip the magic and widen six counts.
.global read_header
.thumb_func
read_header:
    ldr r2,[r4,#120]
    ldrb r2,[r2,#24]
    cmp r2,#4
    beq .Lfast
    ldr r3,=0x021fb04d
    bx r3
.Lfast:
    push {r0-r6,lr}
    adds r4,r1,#0
    mov r2,sp
    movs r1,#16
    bl . + (0x020078d8 - 0x023d5d98)
    add r0,sp,#4
    movs r1,#6
.Lcount:
    ldrh r2,[r0]
    stm r4!,{r2}
    adds r0,#2
    subs r1,#1
    bne .Lcount
    pop {r0-r6,pc}

@ Wait for the next dispatch except for a short northbound job.
@ The original code already assigned all six contiguous buffer ranges.
.global after_offsets
.thumb_func
after_offsets:
    ldr r2,[r4,#120]
    ldrb r2,[r2,#24]
    cmp r2,#4
    bne .Ladvance
    adds r0,r4,#0
    adds r0,#128
    ldr r0,[r0]
    lsrs r0,r0,#10
    beq .Lbody
.Ladvance:
    movs r2,#1
    ldr r0,=0x021fb22f
    bx r0

@ Resume the six native transfers at 0x021fb1d2 for other directions.
@ North reads from the first point through the last 16-bit index.
.global read_body
.thumb_func
read_body:
    ldr r2,[r4,#120]
    ldrb r2,[r2,#24]
    cmp r2,#4
    beq .Lbody
    adds r2,r4,#0
    ldr r0,[r4,#124]
    bx lr
.Lbody:
    ldr r3,[r4,#112]
    ldr r2,[r3,#16]
    ldr r1,[r3,#12]
    subs r1,r1,r2
    ldr r0,[r4,#96]
    lsls r0,r0,#1
    adds r1,r1,r0
    ldr r0,[r4,#124]
    bl . + (0x020078d8 - 0x023d5de2)
    ldr r0,[r4,#104]
    lsls r0,r0,#24
    bne .Ladvance
    ldr r0,[r4,#112]
    movs r2,#1
    str r2,[r0,#24]
    ldr r0,=0x021fb22f
    subs r0,#20             @ release at 0x021fb21a
    bx r0
.balign 4
.ltorg
