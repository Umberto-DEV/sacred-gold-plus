#ifndef SGP_UI_CHECKSUM_H
#define SGP_UI_CHECKSUM_H
/* A 64-byte literal table in the existing executable .text section. A C
 * const with section(".text") produces a second non-executable .text on this
 * compiler; explicit assembler ownership keeps one relocatable text payload.
 * This local symbol is defined here, never an external runtime dependency. */
__asm__(".pushsection .text,\"ax\",%progbits\n.balign 4\n.local r_crc_table\n"
        ".type r_crc_table,%object\nr_crc_table:\n.word 0x00000000,0x1DB71064,0x3B6E20C8,0x26D930AC,0x76DC4190,0x6B6B51F4,0x4DB26158,0x5005713C,0xEDB88320,0xF00F9344,0xD6D6A3E8,0xCB61B38C,0x9B64C2B0,0x86D3D2D4,0xA00AE278,0xBDBDF21C\n"
        ".size r_crc_table,64\n.popsection\n");
extern const unsigned r_crc_table[16];
static unsigned rcrc(unsigned c,const volatile unsigned char *p,unsigned n) {
    while(n--) {
        c^=*p++;c=(c>>4)^r_crc_table[c&15];c=(c>>4)^r_crc_table[c&15];
    }
    return c;
}
#endif
