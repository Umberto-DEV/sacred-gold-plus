.syntax unified
.arch armv5te
.thumb
.text
@ Overlay 1, base 0x021EF874. Install only the ranges in BANNER_SPANS.
@ The other .org gaps contain live instructions in the original overlay.

@ [0x000, 0x048). The native fill already cleared the 32 x 5 tile window.
@ Tile zero is unused. Copy four rows of 17 consecutive 4bpp tiles.
@ Keep r6 (the map-name object), the caller's stack and the VRAM upload.
.global icon_copy
.thumb_func
icon_copy:
    ldr    r0, [r6, #0x34]
    ldr    r0, [r0, #0x14]
    adds   r0, #32
    ldr    r1, [r6, #0x2c]
    movs   r4, #4
.Lrow:
    movs   r5, #68          @ 544 bytes, eight bytes per transfer
.Lcopy:
    ldmia  r0!, {r2, r3}
    stmia  r1!, {r2, r3}
    subs   r5, #1
    bne    .Lcopy
    adds   r1, #240         @ skip 15 cleared tiles (480 bytes)
    adds   r1, #240
    subs   r4, #1
    bne    .Lrow
    b      .Lupload

@ The native callback has saved r4 and lr. During descent, reuse its idle
@ hold counter. A reset or reversal clears this counter in the original code.
.org 0x20
.Ldescend:
    ldrh   r0, [r4, #0x10]
    subs   r0, #1
    bmi    .Lmove
    strh   r0, [r4, #0x10]
    beq    .Ltext           @ third callback, print before moving Y
    cmp    r0, #2
    bne    .Ldraw           @ second callback, read name and draw frame
    pop    {r4, pc}         @ first callback runs on the map change tick
.Lafter_draw:
    ldrh   r0, [r4, #0x10]
    cmp    r0, #1
    bne    .Ltext           @ replacement queued during ascent
    pop    {r4, pc}
.Ltext:
    ldr    r1, [r4, #0x40]
    b      .Lresume_print
.Lafter_print:
    ldrb   r0, [r4, #4]
    cmp    r0, #1
    beq    .Lmove
    movs   r0, #1           @ queued replacement starts descending next tick
    b      .Loriginal_state
.org 0x48
.Lupload:

@ [0x09c, 0x09e). Only the descending case in the native jump table.
.org 0x9c
    .short .Ldescend - .
.org 0xa2
.Lmove:
@ The native stores, clamps and position commits stay in place.
.org 0xa4
    b      .Lease_in
.Lstore_in:
.org 0xe2
    b      .Lease_out
.Lstore_out:
.org 0x10a
.Ldraw:

@ [0x11c, 0x11e) and [0x124, 0x126). Reuse both native draw and print calls.
.org 0x11c
    b      .Lafter_draw
.Lresume_print:
.org 0x124
    b      .Lafter_print
.Loriginal_state:

@ [0x1fa, 0x21c). The original task owns the string and window throughout.
@ Store the icon immediately. A newer request may replace it before display.
.org 0x1fa
    movs   r0, #3
    strh   r0, [r4, #0x10]
    adds   r4, #0x31
    strb   r5, [r4]
    pop    {r3, r4, r5, pc}

@ Offset 38 is hidden, 0 is fully visible. Use the existing Y, including
@ on a reversal. Ten updates each way, at most seven pixels per update.
@ The native BPL after the store requires flags from the subtraction.
.Lease_in:
    movs   r1, #18
    adds   r1, r0, r1
    lsrs   r1, r1, #3
    subs   r0, r0, r1
    b      .Lstore_in
.Lease_out:
    movs   r1, #22
    adds   r1, r0, r1
    lsrs   r1, r1, #3
    adds   r0, r0, r1
    b      .Lstore_out
.org 0x21c
