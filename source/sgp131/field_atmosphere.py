"""Glints in Cherrygrove's breaking waves, using the existing field transfers."""
import struct

from sgp12.rom import sha


# Exact a/0/4/4 and a/1/3/9 archives in all five languages. Offsets below are
# relative to the start of those NARCs, never to the start of a cartridge.
BEFORE = {
    173: '6385837c11139c543884434a54768e7279b485214b7ca309cf8a670d8f98d647',
    268: '6da0ba816a39aa9dc1c110ab99d7ad7d60cbd495a23b7f4f6536fe356f146214',
}
AFTER = {
    173: 'b3e4daa93c9a46a955cc46b5035d342459bed09002b7c5a2c0e444d527ed774c',
    268: '18d7a4bc37d2710b0e184846997a547b8136b3bedd07d6da135f93e1dac47d9b',
}

# Every swave_p_pl in the area texture archive. The only shore using this
# palette in bank 2 is model 4, west of the Cherrygrove Pokémon Center.
PALETTES = {
    2: 0xD180, 7: 0x35D54, 11: 0x5120C, 18: 0x7EBCC,
    19: 0x8429C, 75: 0x15051C, 93: 0x195268, 94: 0x19D3B0,
}

# RGB555, slots 5..8 shade the breaking crest. Slots 9..12 light up two
# trails that spread at different rates and break into beads at high tide.
SHORE = ((10, 26, 27), (29, 31, 30), (12, 29, 27), (22, 31, 28),
         (10, 25, 30), (15, 29, 30), (22, 31, 29), (31, 31, 27))

# Member 2, swave_p.2 through swave_p.6. Runs of (y, x, length) on 32x32
# 4 bpp images. The native sequence plays them backwards on the ebb. Leave
# swave_p.1 identical to the area texture shown before the first transfer.
START = 0x1144
TRAILS = (
    ((4, 5, 3), (5, 8, 2), (5, 23, 3)),
    ((5, 6, 4), (6, 9, 3), (6, 21, 3), (7, 24, 3)),
    ((5, 7, 3), (6, 9, 4), (7, 13, 1), (6, 20, 3), (7, 23, 4), (8, 28, 2)),
    ((6, 7, 2), (7, 9, 5), (8, 15, 2), (7, 19, 3), (8, 22, 4), (9, 28, 2)),
    ((7, 8, 2), (8, 11, 3), (10, 16, 1), (8, 20, 2), (9, 23, 3), (11, 29, 1)),
)


def foam(frames):
    """Set bit 3 only on the chosen nontransparent water texels."""
    if len(frames) != len(TRAILS) * 512:
        raise ValueError('shoreline frame size')
    out = bytearray(frames)
    for frame, runs in enumerate(TRAILS):
        for y, start, length in runs:
            for x in range(start, start + length):
                offset = frame * 512 + y * 16 + x // 2
                shift = (x % 2) * 4
                index = (out[offset] >> shift) & 15
                if not 1 <= index <= 4:
                    raise ValueError('shoreline water index')
                out[offset] |= 8 << shift
    return bytes(out)


def verify(image, *, enabled=True):
    """Authenticate both sides together, including all unused and shared data."""
    for index, digest in (AFTER if enabled else BEFORE).items():
        if sha(image.file(index)) != digest:
            raise ValueError(f'shoreline archive {index}')


def edits(image, *, enabled=True):
    verify(image, enabled=False)
    if not enabled:
        return []
    banks = image.file(173)
    changes = []
    for bank, offset in PALETTES.items():
        if bank == 2:
            colors = struct.pack('<8H', *(r | g << 5 | b << 10 for r, g, b in SHORE))
            start = offset + 5 * 2
        else:
            # The images are shared. Mirror colors 1..4 into unused 9..12
            # so every texel on all other coasts retains its exact RGB555.
            colors = banks[offset + 2:offset + 10]
            start = offset + 9 * 2
        changes.append((f'shore-palette-{bank}', image.files[173][0] + start, colors))
    frames = image.file(268)[START:START + len(TRAILS) * 512]
    return changes + [('shore-foam', image.files[268][0] + START, foam(frames))]
