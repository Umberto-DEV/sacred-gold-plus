// Freestanding ARM946E-S. Plus field camera selector, called in Thumb state.
using Word = unsigned;
using Half = unsigned short;
using Byte = unsigned char;
static_assert(sizeof(Word) == 4 && sizeof(Half) == 2);
using Check = Word (*)(Word);

// Keep the start and end literals independent even when clang can infer the
// size of the table. The constraint itself emits no instructions.
static inline Word address137(Word value) noexcept {
    __asm__ volatile("" : "+l"(value));
    return value;
}

extern "C" Word camera137(Word requested) noexcept {
    const Word id = reinterpret_cast<Check>(0x0203b269u)(requested);
    const auto enabled = *reinterpret_cast<const volatile Byte*>(0x023dfffcu);
    if (!enabled) {
        // Keep all five literals at offsets +0x40 through +0x50 of the slot.
        // ARMv5TE Thumb NOP is a 16-bit mov r8,r8. Check the actual object.
        __asm__ volatile("nop\n\tnop");
        const auto address = address137(0x020f6be0u) + 24u * id + 20u;
        return (*reinterpret_cast<const Word*>(address) >> 12) & 63u;
    }

    // Sorted exceptions pack the map number and a four-bit camera index.
    const auto target = id * 16u;
    Word p = address137(0x023d8a10u);
    const Word end = address137(0x023d8a98u);
    while (p < end) {
        const Word code = *reinterpret_cast<const volatile Half*>(p);
        p = address137(p + 2u);
        if (code < target) continue;
        return code - target < 16u ? code - target : 11u;
    }
    return 11u;
}
