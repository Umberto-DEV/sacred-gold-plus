.syntax unified
.cpu arm946e-s
.thumb
.text
.balign 4

@ Return true only for the active field camera with the downward target
@ offset. CameraZoom changes distance during Fly, not these two angles.
.thumb_func
lower_target:
    ldr r2,=0x021D2204
    ldr r2,[r2]
    cmp r2,#0
    beq .Ldone
    ldr r3,[r2,#60]
    ldr r5,=0x0000e3c2
    cmp r3,r5
    bne .Lno
    adds r2,#70
    ldrh r2,[r2]
    ldr r3,=1857
    cmp r2,r3
    beq .Ldone
.Lno:
    movs r2,#0
.Ldone:
    cmp r2,#0
    bx lr

@ r4 points to the native hop state. +20 holds an absolute offset
@ sampled from the original four-entry sequence, not a velocity.
.thumb_func
.global land
land:
    push {r5,lr}
    bl lower_target
    beq .Lland
    ldr r2,[r4,#20]
    ldr r3,[r1,#4]
    adds r3,r2,r3
    str r3,[r1,#4]
.Lland:
    ldr r3,=0x020247D5
    blx r3
    pop {r5,pc}

@ The trainer position is a temporary copy in the caller's stack frame.
.thumb_func
.global cutin
cutin:
    push {r5,lr}
    bl lower_target
    beq .Lcut
    movs r2,#8
    lsls r2,r2,#12
    ldr r3,[r1,#4]
    subs r3,r3,r2
    str r3,[r1,#4]
.Lcut:
    ldr r3,=0x0224A419
    blx r3
    pop {r5,pc}
.ltorg
