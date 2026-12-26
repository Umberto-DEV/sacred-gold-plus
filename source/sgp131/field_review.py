"""Small offline probes for scene captures, camera presets and projected surfaces.

No emulator state, game art, ROMs or user-specific paths are required.
"""
import argparse
import csv
import json
import math
from pathlib import Path


def vertical(distance, pitch, perspective, target_y):
    """Estimate vertical displacement at the look-at point. DS fx32 and angle units."""
    if distance <= 0 or not 0 < perspective < 16384:
        raise ValueError('invalid camera')
    scale = math.tau / 65536
    angle = -pitch * scale
    depth = distance + target_y * math.sin(angle)
    if depth <= 0:
        raise ValueError('point behind camera')
    return 96 * target_y * math.cos(angle) / (depth * math.tan(perspective * scale))


def compare_pixels(first, second, threshold=8):
    """Count RGB changes and near-black transitions over the entire native display."""
    size = 256*192*3
    if len(first) != size or len(second) != size or not 0 <= threshold <= 255:
        raise ValueError('expected two full 256x192 RGB planes and a byte threshold')
    changed = removed = added = 0
    left, top, right, bottom = 256, 192, 0, 0
    for p in range(0, size, 3):
        a, b = first[p:p+3], second[p:p+3]
        if a == b:
            continue
        changed += 1
        removed += max(a) <= threshold < max(b)
        added += max(b) <= threshold < max(a)
        y, x = divmod(p // 3, 256)
        left, top = min(left, x), min(top, y)
        right, bottom = max(right, x+1), max(bottom, y+1)
    return dict(changed=changed, dark_removed=removed, dark_added=added,
                extent=[left, top, right, bottom] if changed else None)


FIELDS = ('scene_map', 'scene_x', 'scene_z', 'main_loop_jumps', 'active_objects', 'keymask')


def _number(value):
    return int(value, 16) if isinstance(value, str) and value.lower().startswith('0x') else int(value)


def _trace(rows):
    if not rows:
        raise ValueError('empty trace')
    start = int(rows[0]['frame'])
    ticks = []
    last = int(rows[0]['main_loop_jumps'])
    for i, row in enumerate(rows):
        value = int(row['main_loop_jumps'])
        if int(row['frame']) != start+i or value < last:
            raise ValueError('missing frame or reset counter')
        if value > last:
            ticks.append(i)
        last = value
    if len(ticks) < 2:
        raise ValueError('no complete update interval')
    return dict(start=start, intervals=[[i, j-i] for i, j in zip(ticks, ticks[1:])],
                multiple=[i for i in ticks if int(rows[i]['main_loop_jumps']) -
                          int(rows[i-1]['main_loop_jumps']) > 1],
                render_polygons_peak=max(int(row['render_polygons']) for row in rows),
                geometry_vertices_peak=max(int(row['geometry_vertices']) for row in rows))


def compare_traces(first, second):
    if len(first) != len(second):
        raise ValueError('different durations')
    if first and int(first[0]['frame']) != int(second[0]['frame']):
        raise ValueError('different frame origins')
    return dict(first=_trace(first), second=_trace(second),
                mismatches={key: [i for i, (a, b) in enumerate(zip(first, second))
                                  if _number(a[key]) != _number(b[key])] for key in FIELDS})


def _contains(face):
    """Compile the oriented half-planes of a convex triangle or quad."""
    if len(face) not in (3, 4) or not all(math.isfinite(x) and math.isfinite(z) for x, z in face):
        raise ValueError('invalid face')
    edges = [(x, z, u-x, v-z) for (x, z), (u, v) in zip(face, face[1:]+face[:1])]

    def signs(x, z):
        return [dx*(z-b) - dz*(x-a) for a, b, dx, dz in edges]

    turns = [signs(*face[(i+2) % len(face)])[i] for i in range(len(face))]
    if min(turns) > 0:
        return lambda x, z: min(signs(x, z)) >= 0
    if max(turns) < 0:
        return lambda x, z: max(signs(x, z)) <= 0
    raise ValueError('degenerate, crossed or non-convex projection')


def overlap(surface, other, tile):
    """Sample two unions at 8x8 cell centers. Returns hit count and denominator."""
    first = [_contains(face) for face in surface]
    second = [_contains(face) for face in other]
    hits = total = 0
    for i in range(8):
        for j in range(8):
            x, z = tile[0]+(i+.5)/8, tile[1]+(j+.5)/8
            if any(test(x, z) for test in first):
                total += 1
                hits += any(test(x, z) for test in second)
    return hits, total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('images', 'traces'))
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path)
    args = parser.parse_args()
    if args.mode == 'images':
        from PIL import Image

        def read(path):
            with Image.open(path) as image:
                if image.size not in ((256, 192), (256, 384)) or getattr(image, 'n_frames', 1) != 1:
                    raise ValueError('use a single unscaled DS capture')
                return image.crop((0, 0, 256, 192)).convert('RGB').tobytes()

        result = compare_pixels(read(args.before), read(args.after))
    else:
        with args.before.open(newline='') as left, args.after.open(newline='') as right:
            result = compare_traces(list(csv.DictReader(left)), list(csv.DictReader(right)))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
