"""Regression tests for mesh triangulation, clipping and telemetry precision."""

import tempfile
import unittest
from pathlib import Path

import numpy as np

from core.scene import Scene
from utils.file_loader import ModelLoader


class ModelRenderingTests(unittest.TestCase):
    def test_obj_triangle_is_not_emitted_as_a_degenerate_face(self):
        content = "\n".join(
            (
                "v 0 0 0",
                "v 1 0 0",
                "v 0 1 0",
                "f 1/1/1 2/2/2 3/3/3",
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "triangle.obj"
            path.write_text(content, encoding="utf-8")

            vertices, indices, _ = ModelLoader.load_obj(str(path))

        self.assertEqual(len(vertices), 3)
        self.assertEqual(indices.tolist(), [0, 1, 2])

    def test_obj_quad_is_triangulated_once(self):
        content = "\n".join(
            (
                "v 0 0 0",
                "v 1 0 0",
                "v 1 1 0",
                "v 0 1 0",
                "f 1 2 3 4",
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "quad.obj"
            path.write_text(content, encoding="utf-8")

            _, indices, _ = ModelLoader.load_obj(str(path))

        self.assertEqual(indices.tolist(), [0, 1, 2, 0, 2, 3])

    def test_telemetry_camera_uses_compact_clip_range(self):
        scene = Scene()
        target = scene.create_model("AEHF", "cube")
        target.transform.set_scale(9.0, 5.0, 26.0)
        target.transform.set_position(12.0, 0.0, 0.0)
        scene.camera.look_from([0.0, 0.0, 0.0], target.transform.position)
        scene.telemetry_camera_view_active = True

        scene.ensure_camera_far_for_star_background()

        self.assertAlmostEqual(scene.camera.near, 0.024, places=6)
        self.assertLess(scene.camera.far, 60.0)
        self.assertGreater(scene.camera.far, 30.0)

    def test_long_telemetry_rebases_scene_without_changing_relative_motion(self):
        scene = Scene()
        target = scene.create_model("AEHF", "cube")
        scene.update_telemetry_target(
            (1_000_000.0, 2_000_000.0, 3_000_000.0),
            (1_000_010.0, 2_000_020.0, 3_000_005.0),
            reset_reference=True,
        )
        scene.update_telemetry_target(
            (1_000_500.0, 2_001_000.0, 3_001_200.0),
            (1_000_510.0, 2_001_020.0, 3_001_205.0),
        )

        np.testing.assert_allclose(
            scene.get_telemetry_origin_eci(),
            [1_000_500.0, 2_001_000.0, 3_001_200.0],
        )
        np.testing.assert_allclose(
            scene.get_telemetry_camera_position(),
            [0.0, 0.0, 0.0],
        )
        np.testing.assert_allclose(
            target.transform.position,
            [10.0, 20.0, 5.0],
        )
        self.assertAlmostEqual(scene.get_telemetry_distance(), 22.912878, places=5)


if __name__ == "__main__":
    unittest.main()
