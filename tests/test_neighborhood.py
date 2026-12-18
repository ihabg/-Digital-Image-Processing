import unittest

import numpy as np

from dip.neighborhood import are_adjacent, count_components, neighbors


class NeighborhoodTests(unittest.TestCase):
    def test_neighbour_counts_inside_and_at_a_corner(self):
        self.assertEqual(len(neighbors(1, 1, (3, 3), 4)), 4)
        self.assertEqual(len(neighbors(1, 1, (3, 3), 8)), 8)
        self.assertEqual(set(neighbors(0, 0, (3, 3), 4)), {(0, 1), (1, 0)})
        self.assertEqual(len(neighbors(0, 0, (3, 3), 8)), 3)

    def test_diagonal_pixels_connect_only_with_8_adjacency(self):
        mask = np.eye(3, dtype=bool)
        self.assertFalse(are_adjacent(mask, (0, 0), (1, 1), 4))
        self.assertTrue(are_adjacent(mask, (0, 0), (1, 1), 8))
        self.assertFalse(are_adjacent(mask, (0, 0), (0, 1), 8))  # (0, 1) not in set
        self.assertEqual(count_components(mask, 4), 3)
        self.assertEqual(count_components(mask, 8), 1)


if __name__ == "__main__":
    unittest.main()
