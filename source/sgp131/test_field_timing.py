"""Small synthetic observations, independent of any ROM or raw save."""
import unittest

from features.npc.tools import corsa_confine as timing


class FieldTiming(unittest.TestCase):
    def trace(self, jumps):
        return [dict(frame=str(i+501), main_loop_jumps=str(n)) for i, n in enumerate(jumps)]

    def test_first_frame_may_already_be_a_tick(self):
        rows = self.trace([1]*7 + [2, 2, 3])
        self.assertEqual(timing.gaps(rows), [(508, 7), (510, 2)])

    def test_idle_prefix_does_not_invent_a_tick(self):
        self.assertEqual(timing.gaps(self.trace([0, 0, 1, 1, 2])), [(505, 2)])

    def test_truncated_or_reset_counters_cannot_pass_as_smooth(self):
        rows = self.trace([0, 1, 1, 2])
        for invalid in (rows[:2]+rows[3:], self.trace([1, 2, 0, 1]), self.trace([1, 1, 1])):
            with self.assertRaises(ValueError):
                timing.gaps(invalid)

    def test_still_frames_outside_motion_do_not_count(self):
        positions = [0]*5 + [1]*4 + [2]*4 + [3]*9
        hashes = list('aaaab') + list('ccdd') + list('ddeefffffffff')
        self.assertEqual(timing.motion_gaps(positions, hashes, 0, len(positions)),
                         [(7, 2), (11, 4), (13, 2)])

    def test_stalled_picture_is_not_an_empty_success(self):
        for coords, pixels in [([1]*8, 'abababab'), (list(range(8)), 'aaaaaaaa'),
                               (list(range(8)), 'ababa')]:
            with self.assertRaises(ValueError):
                timing.motion_gaps(coords, pixels, 0, 8)
