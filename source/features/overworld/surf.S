.syntax unified
.cpu arm946e-s
.thumb
.text
.balign 4

@ The autoload slot is fixed. Encode Thumb-1 BL to existing ARM9 and
@ overlay-1 functions without introducing external ELF relocations.
.Lstart:
.macro native target
    .set .Ldisp\@, (\target - 0x023d5e04 - (. - .Lstart))
    .if (.Ldisp\@ & 1) || (.Ldisp\@ < -0x400000) || (.Ldisp\@ >= 0x400000)
        .error "Thumb call out of range"
    .endif
    .hword (0xf000 | ((.Ldisp\@ >> 12) & 0x7ff)), (0xf800 | ((.Ldisp\@ >> 1) & 0x7ff))
.endm

@ Surf alone calls this at 021F2206. The native child and its second
@ client stay byte-identical. Task_New clears task+16 in all clients.
.global ride
.thumb_func
ride:
    push {r3-r7,lr}
    movs r4,r0                  @ Surf task
    ldr r5,[r4,#24]             @ field
    movs r6,#0xe4
    ldr r6,[r5,r6]              @ follower
    ldr r7,[r5,#64]
    ldr r7,[r7,#48]             @ player
    movs r0,r5
    native 0x02206268           @ still visible and adjacent?
    cmp r0,#1
    bne .Lrecall
    ldr r0,[r7,#40]
    cmp r0,#3
    bhi .Lrecall
    ldr r1,[r4,#12]
    ldr r1,[r1,#4]
    cmp r0,r1                   @ unchanged facing
    bne .Lrecall
    ldr r0,[r7,#100]
    ldr r1,[r6,#100]
    movs r2,#2
    cmp r0,r1
    bne .Lsign
    ldr r0,[r7,#108]
    ldr r1,[r6,#108]
    movs r2,#0
    cmp r0,r1
.Lsign:
    blt .Ldir
    adds r2,#1
.Ldir:
    ldr r1,[r7,#40]
    cmp r2,r1
    beq .Lrear
    eors r1,r2
    cmp r1,#1
    beq .Lrecall                @ in front
    movs r0,#1
    eors r0,r2
    movs r6,r0                  @ already lateral, preserve side
    movs r0,#1
    str r0,[sp]
    b .Lwater
.Lrear:
    movs r6,#2
    bics r6,r1                  @ west if vertical, north if horizontal
    movs r0,#0
    str r0,[sp]
.Ltry:
    movs r0,r7
    movs r1,r6
    bl dry
    cmp r0,#0
    bne .Lblocked
    movs r0,#0xe4
    ldr r0,[r5,r0]
    movs r1,r6
    bl dry
    cmp r0,#0
    bne .Lblocked
.Lwater:
    movs r0,r7
    movs r1,r6
    bl corner
    cmp r0,#0
    beq .Laccept
.Lblocked:
    ldr r0,[sp]
    cmp r0,#0
    bne .Lrecall
    movs r0,#1
    tst r6,r0
    bne .Lrecall
    adds r6,#1
    b .Ltry
.Lrecall:
    movs r0,r5
    native 0x02205d68           @ same withdrawal as Surf state 5
    pop {r3-r7,pc}
.Laccept:
    movs r0,r4
    native 0x02205ee0           @ enqueue native follower task
    ldr r0,[r5,#16]
    adds r6,#4
    str r6,[r0,#16]             @ one task-local word, 4..7
    pop {r3-r7,pc}

.thumb_func
dry:
    push {r3-r5,lr}
    movs r4,r0
    movs r5,r1
    native 0x02060fa8           @ behavior on side tile
    cmp r0,#0
    beq .Lterrain
    cmp r0,#0x21
    beq .Lterrain
    cmp r0,#0x17                @ shore
    bne .Ldrydone
.Lterrain:
    movs r0,r4
    movs r1,r5
    native 0x02060bb8           @ map, height, object, movement mask
.Ldrydone:
    pop {r3-r5,pc}

.thumb_func
corner:
    push {r3-r7,lr}
    movs r4,r0
    movs r5,r1
    ldr r0,[r4,#40]
    native 0x02060f0c
    ldr r6,[r4,#100]
    adds r6,r6,r0
    movs r0,r5
    native 0x02060f0c
    adds r6,r6,r0
    ldr r0,[r4,#40]
    native 0x02060f18
    ldr r7,[r4,#108]
    adds r7,r7,r0
    movs r0,r5
    native 0x02060f18
    adds r7,r7,r0
    movs r0,r4
    native 0x0205f52c
    movs r5,r0
    movs r1,r6
    movs r2,r7
    native 0x02054918
    cmp r0,#0x10
    beq .Lcheck
    cmp r0,#0x15
    beq .Lcheck
    cmp r0,#0x17
    bne .Ldeny
.Lcheck:
    movs r0,#0
    str r0,[sp]
    movs r0,r5
    movs r1,r4
    adds r1,#112
    movs r2,r6
    movs r3,r7
    native 0x020549f4
    cmp r0,#0
    bne .Ldeny
    movs r0,r4
    movs r1,r6
    ldr r2,[r4,#104]
    movs r3,r7
    native 0x02060ca8
    pop {r3-r7,pc}
.Ldeny:
    movs r0,#1
    pop {r3-r7,pc}

@ Replace only ADD/STR into the temporary XYZ buffer in ov01_021F93AC.
@ Restore r0..r7 and flags as if the ADD/STR ran unmodified. The caller
@ already saved its return address and returns by POP {...,pc}.
.global draw
.thumb_func
draw:
    push {r0-r3,r5-r7,lr}
    adds r0,r3,r0
    str r0,[r4,#8]
    ldr r1,[r5,#8]
    cmp r1,#0xfd
    bne .Lout
    movs r0,r5
    native 0x0205f52c
    ldr r1,[r0,#16]
    cmp r1,#0
    beq .Lout
    ldr r2,[r1,#4]
    ldr r3,=0x02205f01
    cmp r2,r3
    bne .Lout
    ldr r2,[r1,#16]
    cmp r2,#4
    blo .Lout
    cmp r2,#7
    bhi .Lout
    ldr r3,[r1]
    cmp r3,#0
    beq .Lout
    ldr r3,[r3,#4]
    ldr r1,=0x021f2119
    cmp r3,r1
    bne .Lout
    movs r3,#0xe4
    ldr r3,[r0,r3]
    cmp r3,r5
    bne .Lout
    @ The builder authenticates this whole block, then redirects the next
    @ instruction to passage.S. The original calculation stays in place
    @ so the two-byte change can be checked and reversed independently.
    ldr r0,[r0,#64]
    ldr r0,[r0,#48]
    adds r0,#112
    movs r1,#2
    ands r1,r2
    lsls r1,r1,#2
    adds r5,#112                @ source position only, preserve species/pose offsets
    movs r6,r5
    ldr r3,[r6,r1]
    ldr r5,[r0,r1]
    subs r3,r3,r5
    bpl .Labs
    rsbs r3,r3,#0
.Labs:
    movs r5,#1
    lsls r5,r5,#16
    subs r3,r5,r3
    bmi .Lout
    @ Open quickly, hold at one tile near the shoulder, then close.
    lsls r3,r3,#1
    cmp r3,r5
    bls .Llimit
    movs r3,r5
.Llimit:
    lsls r2,r2,#31
    bne .Lplus
    rsbs r3,r3,#0
.Lplus:
    movs r2,#8
    subs r1,r2,r1
    ldr r0,[r0,r1]
    adds r0,r0,r3
    ldr r2,[r6,r1]
    subs r0,r0,r2
    ldr r2,[r4,r1]
    adds r0,r0,r2
    str r0,[r4,r1]
.Lout:
    ldr r0,=0x021F93D3          @ LR from 021F93CE before the hook
    mov lr,r0
    pop {r0-r3,r5-r7}
    adds r0,r3,r0
    pop {pc}
.ltorg

@ The field initializer normally reads the preset from LocalFieldData.
@ Use the native preset in two basements and two lighthouse rooms
@ at draw setup only. Preserve the saved value for warps and future versions.
.thumb_func
.global indoor
indoor:
    push {r1,lr}
    ldr r1,[r0]
    adds r0,#106
    ldrb r0,[r0]
    cmp r0,#11
    bne .Lkeep
    cmp r1,#200
    beq .Lwide
    cmp r1,#202
    beq .Lwide
    cmp r1,#222
    beq .Lhigh
    cmp r1,#223
    bne .Lkeep
.Lhigh:
    movs r0,#0
    pop {r1,pc}
.Lwide:
    movs r0,#4
.Lkeep:
    pop {r1,pc}
.balign 4
