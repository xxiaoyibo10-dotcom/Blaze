"""Focused UI-to-engine regressions; run with unittest discovery."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PIL import Image
from PyQt5.QtWidgets import QApplication
from core.camera import Camera
from core.scene import Scene
from ui.control_panel import CameraPanel, RenderPanel
from utils.star_catalog_loader import convert_star_catalog_to_points


class ArrayRenderer:
    """Replace only GPU drawing; keep frame iteration and PNG export real."""
    def __init__(self, widget):
        pass

    def initialize(self, width, height):
        self.width, self.height = width, height

    def render_frame(self, scene):
        return np.zeros((self.height, self.width, 4), dtype=np.uint8)

    def cleanup(self):
        pass


class CameraRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_equatorial_apply_updates_fields_and_view(self):
        camera = Camera()
        camera.set_fov(10)
        panel = CameraPanel(camera)
        notifications = []
        panel.camera_changed.connect(lambda: notifications.append(camera.get_view_matrix()))
        panel.right_ascension.setValue(254)
        panel.declination.setValue(6.7)
        self.assertEqual(notifications, [])
        panel.apply_sky_button.click()
        np.testing.assert_array_equal(camera.position, [0, 0, 0])
        points, _ = convert_star_catalog_to_points(
            np.array([[np.radians(254), np.radians(6.7), 1]]), radius=200
        )
        np.testing.assert_allclose(camera.target, points[0], atol=3e-5)
        np.testing.assert_allclose(
            [panel.target_x.value(), panel.target_y.value(), panel.target_z.value()],
            camera.target, atol=1e-6,
        )
        self.assertEqual([panel.pos_x.value(), panel.pos_y.value(), panel.pos_z.value()], [0, 0, 0])
        self.assertEqual(camera.fov, 10)
        self.assertEqual(len(notifications), 1)
        # The requested catalog direction lies on the view's optical axis.
        view_point = notifications[0] @ np.append(points[0], 1)
        # Star catalog angles are float32; allow their sub-arcsecond rounding.
        np.testing.assert_allclose(view_point[:2], [0, 0], atol=1e-4)
        self.assertLess(view_point[2], 0)
        panel.close()

    def test_equatorial_boundaries(self):
        camera = Camera()
        for dec in (-90, 0, 90):
            camera.set_equatorial_direction(360, dec)
            matrix = camera.get_view_matrix()
            self.assertTrue(np.isfinite(matrix).all())
            self.assertAlmostEqual(float(np.linalg.det(matrix[:3, :3])), 1, places=5)
        with self.assertRaises(ValueError):
            camera.set_equatorial_direction(0, 91)

    def test_custom_resolution_and_single_frame_export(self):
        panel = RenderPanel(None, Scene())
        with tempfile.TemporaryDirectory() as output:
            panel.resolution_preset.setCurrentIndex(panel.resolution_preset.count() - 1)
            panel.custom_width.setValue(2048)
            panel.custom_height.setValue(2048)
            panel.start_frame.setValue(0)
            panel.end_frame.setValue(1)
            panel.output_path.setText(output)
            panel.filename_pattern.setText("sky_{:05d}")
            with patch("core.render.FrameRenderer", ArrayRenderer):
                panel.start_render()
            files = list(Path(output).iterdir())
            self.assertEqual([p.name for p in files], ["sky_00000.png"])
            with Image.open(files[0]) as image:
                self.assertEqual(image.size, (2048, 2048))
            self.assertEqual(panel.progress_bar.value(), 100)
            self.assertTrue(panel.render_btn.isEnabled())
        panel.close()

    def test_invalid_frame_range_does_not_start(self):
        panel = RenderPanel(None, Scene())
        panel.start_frame.setValue(5)
        panel.end_frame.setValue(1)
        with patch.object(panel.render_engine, "start_render") as start:
            panel.start_render()
            start.assert_not_called()
        panel.close()


if __name__ == "__main__":
    unittest.main()
