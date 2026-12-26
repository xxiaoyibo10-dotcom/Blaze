"""Tests for star-catalog magnitude selection."""

import unittest

import numpy as np

from utils.star_catalog_loader import select_brightest_stars


class StarCatalogSelectionTests(unittest.TestCase):
    def test_magnitude_limits_are_inclusive(self):
        data = np.array(
            [
                [0.0, 0.0, -1.7],
                [0.1, 0.1, -1.6],
                [0.2, 0.2, 3.5],
                [0.3, 0.3, 6.0],
                [0.4, 0.4, 6.1],
            ],
            dtype=np.float32,
        )

        selected = select_brightest_stars(
            data,
            magnitude_min=-1.6,
            magnitude_max=6.0,
        )

        np.testing.assert_allclose(selected[:, 2], [-1.6, 3.5, 6.0])

    def test_point_cap_is_applied_after_magnitude_filter(self):
        data = np.array(
            [
                [0.0, 0.0, 8.0],
                [0.1, 0.1, 3.0],
                [0.2, 0.2, -1.0],
                [0.3, 0.3, 2.0],
            ],
            dtype=np.float32,
        )

        selected = select_brightest_stars(
            data,
            max_points=2,
            magnitude_min=-1.6,
            magnitude_max=6.0,
        )

        np.testing.assert_array_equal(selected[:, 2], [-1.0, 2.0])


if __name__ == "__main__":
    unittest.main()
