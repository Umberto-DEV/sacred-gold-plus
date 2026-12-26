.syntax unified
.cpu arm946e-s
.thumb
.text
.balign 4

@ The pose caller compares the result with 10. Two verified sprite
@ descriptors share category 19 and return byte 0 at offset 2.
@ Keep the full ID in r0 for the original lookup, including ID 194.
.global pose_category
.thumb_func
pose_category:
    ldr  r1, .Lfirst
    subs r1, r0, r1
    cmp  r1, #1
    bhi  .Loriginal
    movs r0, #0
    bx   lr
.balign 4
.Lfirst:
    .word 519

@ Only the first 16 bytes are installed. Resolve the tail branch to
@ the existing overlay thunk at 0x021FA298 without touching the gap.
.org 0x48, 0
.Loriginal:
