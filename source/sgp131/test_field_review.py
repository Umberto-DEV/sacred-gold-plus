"""Small reproducible examples for maintainers with no game or emulator."""
import math
import unittest

from . import field_review as review


class FieldReview(unittest.TestCase):
    def test_projection_is_a_screening_heuristic(self):
        self.assertAlmostEqual(review.vertical(2186281, -7230, 1857, 0), 0)
        self.assertAlmostEqual(review.vertical(2186281, -7230, 1857, -32768), -6.21, delta=.05)
        for args in ((1, 0, 0, 0), (0, 0, 100, 0), (100, -8192, 1857, -200)):
            with self.assertRaises(ValueError):
                review.vertical(*args)

    def test_a_black_corner_can_leave_ticks_unchanged(self):
        base = bytes([20])*256*192*3
        frame = bytearray(base)
        frame[:15] = bytes(15)
        frame[256*3:256*3+12] = bytes(12)
        self.assertEqual(review.compare_pixels(frame, base),
                         dict(changed=9, dark_removed=9, dark_added=0, extent=[0, 0, 5, 2]))
        self.assertIsNone(review.compare_pixels(base, base)['extent'])
        self.assertEqual(review.compare_pixels(base, frame)['dark_added'], 9)
        for a,b in [(base[:-3], base), (base, base+base)]:
            with self.assertRaises(ValueError):
                review.compare_pixels(a, b)

    @staticmethod
    def rows():
        return [dict(frame=100+i, scene_map=2, scene_x=3, scene_z=49-i//4,
                     main_loop_jumps=n, active_objects=3, keymask=4031,
                     render_polygons=200, geometry_vertices=600)
                for i,n in enumerate([8,8,9,9,9,10,11,11,12])]

    def test_include_neighbors_of_a_long_interval(self):
        left, right = self.rows(), self.rows()
        right[3]['scene_z'] = 1
        right[4]['render_polygons'] = 205
        data = review.compare_traces(left, right)
        self.assertEqual(data['first']['intervals'], [[2, 3], [5, 1], [6, 2]])
        self.assertEqual(data['second']['render_polygons_peak'], 205)
        self.assertEqual(data['mismatches']['scene_z'], [3])
        self.assertFalse(data['mismatches']['main_loop_jumps'])

    def test_reject_incomplete_or_reset_trace(self):
        rows = self.rows()
        for bad in ([dict(row, frame=int(row["frame"])+1) for row in rows], rows[1:], rows[:5]+rows[6:], rows[:5]+[dict(rows[5],main_loop_jumps=2)]+rows[6:]):
            with self.assertRaises(ValueError):
                review.compare_traces(rows,bad)

    def test_projection_overlap_does_not_authorize_removal(self):
        tile = [(0,0), (1,0), (1,1), (0,1)]
        half = [(0,0), (1,0), (0,1)]
        self.assertEqual(review.overlap([tile], [tile], (0,0)), (64,64))
        self.assertEqual(review.overlap([tile], [half], (0,0)), (36,64))
        self.assertEqual(review.overlap([half, half[::-1]], [tile], (0,0)), (36,36))
        self.assertEqual(review.overlap([tile], [half], (1,0)), (0,0))
        for bad in [[(0,0)]*3,[(0,0),(math.inf,0),(1,1)],[(0,0),(1,1),(0,1),(1,0)]]:
            with self.assertRaises(ValueError):
                review.overlap([bad], [tile], (0,0))

    def test_hex_keymask_in_runtime_csv(self):
        rows = self.rows()
        a = [dict(r, keymask='0x7f03bf', scene_map='038') for r in rows]
        b = [dict(r, keymask=0x7f03bf, scene_map=38) for r in rows]
        self.assertFalse(any(review.compare_traces(a, b)['mismatches'].values()))
