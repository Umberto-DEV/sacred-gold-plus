.syntax unified
.cpu arm946e-s
.thumb

/* The passive step counter needs the journal only when charge can grow.
 * A valid record already participates in training_save independently of
 * shiny_admitted. A missing record still needs first-use admission. Leave
 * all actual reads and writes to the original owner, including live checks. */
.thumb_func
step:
    ldr r1, =0x023D3000          /* TrainingState */
    ldr r2, [r1]
    ldr r3, =0x31544E52
    cmp r2, r3
    bne legacy
    ldr r2, [r1, #4]
    ldr r3, =0x023CB214          /* ShinyRuntime.save */
    ldr r3, [r3]
    cmp r2, r3
    bne legacy
    cmp r3, #0
    beq legacy
    ldr r2, [r1, #12]           /* writable */
    cmp r2, #1
    bne legacy
    ldr r2, [r1, #16]           /* SGP_TRAIN_VALID */
    cmp r2, #1
    bne legacy
    adds r1, #240               /* journal.shiny_rng */
    ldrb r2, [r1, #7]           /* mode */
    cmp r2, #0
    beq inactive
    ldrh r2, [r1, #4]           /* target */
    cmp r2, #0
    bne legacy
inactive:
    movs r0, #0
    bx lr
legacy:
    ldr r3, =0x023C9509         /* read_saved, with the original output pointer */
    bx r3
.ltorg

/* Called inside sector_owner after the 32-byte lease check. The original
 * caller storage_ready has a 452-byte word-aligned scratch record at SP+32.
 * sector_owner uses another 128 bytes and saves its caller at SP+124.
 * Reuse that record only for this exact read-only call. */
.thumb_func
batch:
    ldr r0, [sp, #8]            /* claim */
    cmp r0, #2
    bne slow
    ldr r0, [sp, #124]
    ldr r1, =0x023D1B91
    cmp r0, r1
    beq begin
slow:
    movs r4, #0                 /* Replay both displaced instructions. */
    movs r0, #32
    bx lr
begin:
    movs r5, #0                 /* offset in sector r7 */
again:
    movs r4, #1
    lsls r4, r4, #8             /* 16 x 256 bytes per sector */
    cmp r5, r6                  /* marker offset 0x400 */
    bne read
    adds r5, #32
    movs r4, #224               /* exclude the already validated 32-byte lease */
read:
    adds r0, r5, r7
    add r1, sp, #160
    movs r2, r4
    ldr r3, =0x0202877D
    blx r3
    cmp r0, #0
    beq failed
    movs r0, #0
    add r1, sp, #160
scan:
    ldr r2, [r1, r0]
    adds r2, #1                 /* Only 0xffffffff is erased. */
    bne failed
    adds r0, #4
    cmp r0, r4
    bne scan
    adds r5, r5, r4
    lsrs r2, r5, #12
    beq again
    movs r4, #1
    b done
failed:
    movs r4, #0
done:
    ldr r3, =0x023D1701         /* sector_owner epilogue returns r4 */
    bx r3
.ltorg
