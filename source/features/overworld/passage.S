.syntax unified
.cpu arm946e-s
.thumb
.text
.balign 4

@ Only reached after draw in surf.S has checked the object, follower,
@ task, parent and side. r0 = field, r2 = side + 4, r4 = transient
@ position, r5 = follower. The caller saves r5-r7 and returns at 5FB8.
.global passage
.thumb_func
passage:
    ldr r1,[r0,#16]
    ldr r6,[r0,#64]
    ldr r6,[r6,#48]
    ldr r7,[r6,#40]
    cmp r7,#3
    bhi out
    subs r2,#4
    movs r3,r7
    eors r3,r2
    cmp r3,#2
    blo out
    adds r5,#112
    adds r6,#112
    movs r0,#2
    ands r0,r2
    lsls r0,r0,#2
    ldr r3,[r5,r0]
    ldr r0,[r6,r0]
    subs r3,r3,r0
    bpl distance
    rsbs r3,r3,#0

@ One tile is 16 model units. Reject distances beyond the working range.
distance:
    lsrs r3,r3,#12
    cmp r3,#16
    bhi out
    ldr r0,[r1,#8]
    cmp r0,#2
    blo out
    beq walk
    cmp r0,#5
    bhi out
    beq jump
    ldr r1,[r1,#12]             @ states 3 and 4 share an eleven-update wait
    cmp r1,#0
    beq out
    ldr r0,[r1]
    cmp r0,#11
    bhi out
    adds r0,#16
    b rear

@ The jump advances two units per update. Keep the original landing vector.
jump:
    lsrs r0,r3,#1
    adds r0,#27
    cmp r0,#35
    bhs out
    b rear

@ The walk advances one unit per update. At rest leave the vector alone.
walk:
    movs r0,#16
    subs r0,r0,r3
    beq out
    cmp r3,#0
    bne rear
    movs r3,#2
    ands r3,r7
    lsls r3,r3,#2
    ldr r1,[r5,r3]
    ldr r3,[r6,r3]
    subs r1,r1,r3
    bpl adjacent
    rsbs r1,r1,#0

@ For a follower already at the side, retain that side and ease outward.
adjacent:
    lsrs r1,r1,#12
    cmp r1,#16
    bhs out
    b lookup
rear:
    movs r1,#0

@ Select a row by the step, the native wait counter or the jump distance.
lookup:
    push {r1,r2,r7}
    cmp r7,#2
    bhs horizontal
    adds r0,#36
    movs r2,r7
horizontal:
    movs r1,#1
    ands r1,r2
    adds r1,#2
    lsls r0,r0,#2
    adr r3,tables
    adds r0,r0,r3
    ldrsb r3,[r0,r1]
    ldrb r2,[r0,#1]
    movs r1,#0
    ldrsb r1,[r0,r1]
    pop {r0}
    cmp r0,#0
    beq height
    lsrs r7,r0,#1
    subs r2,r2,r7
    movs r7,#16
    subs r7,r7,r0
    muls r3,r7
    asrs r3,r3,#4

@ Replace the base and jump heights. Keep the other pose offsets.
height:
    lsls r3,r3,#12
    ldr r0,[r4,#4]
    ldr r7,[r5,#4]
    subs r0,r0,r7
    ldr r7,[r5,#16]
    subs r0,r0,r7
    ldr r7,[r6,#4]
    adds r0,r0,r7
    adds r0,r0,r3
    str r0,[r4,#4]
    pop {r0,r7}                 @ selected side and direction of travel
    cmp r7,#2
    blo sign
    cmp r1,#22                  @ keep the tip of the turn within the front tile
    blt sign
    ldr r3,[r5]
    str r3,[r4]

@ Use the center of the trainer as the origin on each axis.
sign:
    lsls r3,r7,#31
    bne side
    rsbs r1,r1,#0
side:
    lsls r3,r0,#31
    bne axes
    rsbs r2,r2,#0
axes:
    cmp r7,#2
    bhs write_position
    movs r0,r1
    movs r1,r2
    movs r2,r0
write_position:
    lsls r1,r1,#12
    lsls r2,r2,#12
    ldr r0,[r4]
    ldr r3,[r5]
    subs r0,r0,r3
    ldr r3,[r6]
    adds r0,r0,r3
    adds r0,r0,r1
    str r0,[r4]
    ldr r0,[r4,#8]
    ldr r3,[r5,#8]
    subs r0,r0,r3
    ldr r3,[r6,#8]
    adds r0,r0,r3
    adds r0,r0,r2
    str r0,[r4,#8]

@ Resume the existing flag and register restoration in draw.
out:
    ldr r0,=0x023d5fb9
    bx r0
.ltorg
.balign 4
@ Row layout in whole units, signed except for the side distance.
@ Forward distance, side distance, height for north, height for south.
@ For horizontal travel the height follows the selected side. For vertical
@ travel it follows the direction of travel. The lower horizontal route
@ stays at or above -8 to keep the feet above the shore in the rock test.
@ The caller keeps the original poses at the two endpoints.
tables:
    @ Horizontal travel
    .byte -16,   0,   0,   0   @ start
    .byte -18,   3,   1,  -1   @ walk
    .byte -18,   5,   1,  -1
    .byte -19,   8,   2,  -2
    .byte -19,  10,   3,  -3
    .byte -18,  13,   3,  -3
    .byte -18,  15,   4,  -4
    .byte -17,  17,   5,  -5
    .byte -16,  19,   7,  -7
    .byte -15,  21,   8,  -8
    .byte -13,  22,   9,  -8
    .byte -11,  22,  11,  -8
    .byte  -9,  23,  12,  -8
    .byte  -7,  23,  13,  -8
    .byte  -5,  23,  14,  -8
    .byte  -2,  23,  14,  -8
    .byte   0,  23,  15,  -8   @ end of walk
    .byte   2,  23,  15,  -8   @ wait
    .byte   4,  23,  15,  -8
    .byte   6,  23,  15,  -8
    .byte   8,  23,  14,  -8
    .byte  10,  23,  14,  -8
    .byte  12,  23,  13,  -8
    .byte  14,  23,  12,  -8
    .byte  16,  23,  10,  -8
    .byte  18,  23,   9,  -8
    .byte  20,  22,   7,  -7
    .byte  21,  21,   5,  -5
    .byte  22,  19,   3,  -4   @ jump
    .byte  23,  17,   1,  -4
    .byte  23,  13,  -1,  -4
    .byte  23,  10,  -3,  -5
    .byte  22,   6,  -5,  -6
    .byte  21,   3,  -7,  -7
    .byte  19,   1,  -8,  -8
    .byte  16,   0,  -8,  -8   @ end

    @ Vertical travel
    .byte -16,   0,   0,   0   @ start
    .byte -16,   4,   0,   0   @ walk
    .byte -16,   8,   0,   0
    .byte -16,  12,   0,   0
    .byte -16,  15,   0,   0
    .byte -16,  18,   0,   0
    .byte -15,  21,   0,   0
    .byte -14,  22,   0,   0
    .byte -13,  23,   0,   0
    .byte -11,  23,   0,   0
    .byte -10,  23,   0,   0
    .byte  -8,  23,   0,   0
    .byte  -7,  23,   0,   0
    .byte  -5,  23,   0,   0
    .byte  -3,  23,   0,   0
    .byte  -2,  23,   0,   0
    .byte   0,  23,   0,   0   @ end of walk
    .byte   2,  23,   1,  -1   @ wait
    .byte   4,  23,   1,  -1
    .byte   5,  23,   2,  -2
    .byte   7,  23,   2,  -2
    .byte   9,  23,   3,  -3
    .byte  11,  23,   4,  -4
    .byte  13,  23,   5,  -5
    .byte  15,  23,   6,  -6
    .byte  17,  22,   7,  -7
    .byte  18,  22,   8,  -8
    .byte  20,  21,   9,  -9
    .byte  20,  19,  10, -10   @ jump
    .byte  21,  16,  11, -11
    .byte  21,  14,  11, -11
    .byte  21,  11,  10, -11
    .byte  20,   8,   7, -10
    .byte  19,   5,   3, -10
    .byte  18,   2,  -2,  -9
    .byte  16,   0,  -8,  -8   @ end
