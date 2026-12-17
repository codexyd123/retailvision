"""Synthetic footpoints isolate the gate geometry from the detector and tracker."""
import unittest

from crossing import Gate


class GateTests(unittest.TestCase):
    def setUp(self):
        # Horizontal segment with positive Y pointing into the store.
        self.gate = Gate((0, 10), (20, 10), margin=2, max_gap=500)

    def test_wait_for_confirmation_but_log_interpolated_crossing_time(self):
        self.assertIsNone(self.gate.observe(0, 3, (8, 7)))
        self.assertIsNone(self.gate.observe(100, 3, (8, 11)))
        event = self.gate.observe(200, 3, (8, 12))
        self.assertEqual((event.frame, event.track_id, event.direction), (75, 3, "IN"))
        self.assertIsNone(self.gate.observe(300, 3, (8, 15)))
        self.assertEqual(self.gate.observe(400, 3, (8, 5)).direction, "OUT")

    def test_jitter_and_turnaround_inside_margin(self):
        for i, y in enumerate([7, 9, 10, 11, 9, 10, 7]):
            self.assertIsNone(self.gate.observe(100 * i, 7, (5, y)))

    def test_starting_in_margin_cannot_establish_direction(self):
        self.assertIsNone(self.gate.observe(0, 1, (5, 9)))
        self.assertIsNone(self.gate.observe(100, 1, (5, 14)))

    def test_intersection_must_be_on_finite_segment(self):
        self.gate.observe(0, 1, (23, 6))
        self.assertIsNone(self.gate.observe(100, 1, (21, 14)))
        self.gate.observe(0, 2, (16, 6))
        self.assertEqual(self.gate.observe(100, 2, (22, 14)).direction, "IN")

    def test_reversed_line_and_opposing_trajectories(self):
        gate = Gate((20, 10), (0, 10), margin=2, max_gap=500)
        gate.observe(0, 1, (3, 7))
        gate.observe(0, 2, (17, 13))
        self.assertEqual(gate.observe(500, 1, (3, 13)).direction, "OUT")
        self.assertEqual(gate.observe(500, 2, (17, 7)).direction, "IN")

    def test_expired_and_new_ids_cannot_bridge_an_occlusion(self):
        self.gate.observe(0, 1, (8, 6))
        self.assertIsNone(self.gate.observe(100, 2, (8, 14)))
        self.assertIsNone(self.gate.observe(501, 1, (8, 14)))
        self.gate.expire(601)
        self.assertEqual(set(self.gate.states), {1})

    def test_reject_degenerate_gate(self):
        with self.assertRaises(ValueError):
            Gate((0, 1), (0, 1), margin=2, max_gap=500)


if __name__ == "__main__":
    unittest.main()
