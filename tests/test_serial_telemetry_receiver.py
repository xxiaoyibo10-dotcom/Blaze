"""Tests for serial telemetry decoding and serial-panel display."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt5.QtWidgets import QApplication
import config
from core.camera import Camera
from core.scene import Scene
from ui.control_panel import CameraPanel, LightPanel, ModelPanel, SerialPanel
from utils.math_utils import quaternion_to_euler_zyx
from utils.serial_star_receiver import (
    SerialStarReceiver,
    TELEMETRY_FOOTER,
    TELEMETRY_HEADER,
    TELEMETRY_PAYLOAD,
)


def make_telemetry_frame(
    time_value=39417.0,
    chaser_position=(1.0, 2.0, 3.0),
    target_position=(7.0, 8.0, 9.0),
):
    values = (
        time_value,
        *chaser_position,
        4.0, 5.0, 6.0,
        *target_position,
        10.0, 11.0, 12.0,
        0.5, -0.5, 0.25, 0.75,
        -11.0, -22.0, -33.0,
        44.0, -55.0, 66.0,
    )
    return (
        TELEMETRY_HEADER
        + TELEMETRY_PAYLOAD.pack(*values)
        + bytes([TELEMETRY_FOOTER])
    )


class SerialTelemetryReceiverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.receiver = SerialStarReceiver()
        self.frames = []
        self.star_frames = []
        self.receiver.telemetry_received.connect(self.frames.append)
        self.receiver.frame_ready.connect(self.star_frames.append)

    def test_telemetry_split_merge_and_fields(self):
        frame = make_telemetry_frame()
        self.receiver._process_bytes(frame[:30])
        self.assertIsNone(self.receiver.stream_mode)

        self.receiver._process_bytes(frame[30:80])
        self.assertIsNone(self.receiver.stream_mode)

        self.receiver._process_bytes(frame[80:] + frame)
        self.assertEqual(self.receiver.stream_mode, "telemetry")
        self.assertEqual(len(self.frames), 2)
        self.assertEqual(self.receiver.telemetry_frame_count, 2)

        parsed = self.frames[0]
        self.assertEqual(parsed.time, 39417.0)
        self.assertEqual(parsed.chaser_position, (1.0, 2.0, 3.0))
        self.assertEqual(parsed.target_velocity, (10.0, 11.0, 12.0))
        self.assertEqual(parsed.quaternion, (0.5, -0.5, 0.25, 0.75))
        self.assertIn("遥测 t=39417.000s", parsed.format_log())

    def test_telemetry_resynchronizes_after_noise_and_bad_tail(self):
        frame = make_telemetry_frame()
        self.receiver._process_bytes(b"noise" + frame)
        self.assertEqual(len(self.frames), 1)

        bad_frame = TELEMETRY_HEADER + TELEMETRY_PAYLOAD.pack(*([0.0] * 23)) + b"\x00"
        self.receiver._process_bytes(bad_frame + frame)
        self.assertEqual(len(self.frames), 2)
        self.assertEqual(self.frames[-1].time, 39417.0)

    def test_text_star_protocol_remains_supported(self):
        self.receiver._process_bytes(b"BEGIN\n1.0,2.0,3.0\nEND\n")
        self.assertEqual(self.receiver.stream_mode, "text")
        self.assertEqual(self.receiver.row_count, 1)
        self.assertEqual(len(self.frames), 0)
        self.assertEqual(len(self.star_frames), 1)
        self.assertEqual(self.star_frames[0].shape, (1, 3))

    def test_serial_panel_displays_decoded_telemetry(self):
        scene = Scene()
        target_model = scene.create_model("AEHF.obj", "sphere")
        target_model.transform.set_position(2.0, 3.0, 4.0)
        panel = SerialPanel(scene)
        panel.receiver._process_bytes(make_telemetry_frame())

        self.assertIn("1 帧遥测数据", panel.stats_label.text())
        self.assertIn("遥测 t=39417.000s", panel.log_text.toPlainText())
        self.assertNotIn("Cannot parse serial star row", panel.log_text.toPlainText())
        camera_model = scene.get_telemetry_camera_model()
        self.assertIsNotNone(camera_model)
        camera_position = scene.get_telemetry_camera_position()
        self.assertIsNotNone(camera_position)
        np.testing.assert_allclose(
            camera_model.transform.position,
            camera_position,
        )
        np.testing.assert_allclose(camera_position, [0.0, 0.0, 0.0])
        np.testing.assert_allclose(target_model.transform.position, [6.0, 6.0, 6.0])

        next_frame = make_telemetry_frame(
            time_value=39418.0,
            target_position=(7.0, 9.0, 10.0),
        )
        panel.receiver._process_bytes(next_frame)
        np.testing.assert_allclose(
            target_model.transform.position,
            [6.0, 7.0, 7.0],
            atol=1e-6,
        )
        camera_position = scene.get_telemetry_camera_position()
        np.testing.assert_allclose(camera_position, [0.0, 0.0, 0.0])
        np.testing.assert_allclose(
            target_model.transform.position - camera_position,
            [6.0, 7.0, 7.0],
            atol=1e-6,
        )
        panel.close()

    def test_telemetry_without_aehf_model_reports_warning_once(self):
        panel = SerialPanel(Scene())
        panel.receiver._process_bytes(make_telemetry_frame())
        panel.receiver._process_bytes(make_telemetry_frame())

        log = panel.log_text.toPlainText()
        self.assertEqual(log.count("未找到名称包含 AEHF 的目标模型"), 1)
        panel.close()

    def test_real_meter_positions_follow_data_without_first_frame_anchor(self):
        scene = Scene()
        target_model = scene.create_model("AEHF.obj", "sphere")

        scene.update_telemetry_target(
            (1000.0, 2000.0, 3000.0),
            (1010.0, 2020.0, 3005.0),
            reset_reference=True,
        )
        self.assertAlmostEqual(
            scene.get_telemetry_distance(),
            np.linalg.norm([10.0, 20.0, 5.0]),
            places=5,
        )
        np.testing.assert_allclose(scene.get_telemetry_origin_eci(), [1000.0, 2000.0, 3000.0])
        np.testing.assert_allclose(scene.get_telemetry_chaser_eci(), [1000.0, 2000.0, 3000.0])
        np.testing.assert_allclose(scene.get_telemetry_target_eci(), [1010.0, 2020.0, 3005.0])
        camera_position = scene.get_telemetry_camera_position()
        np.testing.assert_allclose(camera_position, [0.0, 0.0, 0.0])
        np.testing.assert_allclose(target_model.transform.position, [10.0, 20.0, 5.0])
        expected_rotation = quaternion_to_euler_zyx(*config.TARGET_FIXED_QUATERNION)
        np.testing.assert_allclose(
            target_model.transform.rotation,
            expected_rotation,
            atol=1e-5,
        )
        default_light = scene.light_manager.lights[0]
        np.testing.assert_allclose(default_light.position, [15.0, 25.0, 10.0])

        scene.update_telemetry_target(
            (1002.0, 2005.0, 3001.0),
            (1015.0, 2026.0, 3007.0),
        )
        camera_position = scene.get_telemetry_camera_position()
        np.testing.assert_allclose(camera_position, [2.0, 5.0, 1.0])
        np.testing.assert_allclose(target_model.transform.position, [15.0, 26.0, 7.0])
        np.testing.assert_allclose(
            target_model.transform.rotation,
            expected_rotation,
            atol=1e-5,
        )
        np.testing.assert_allclose(default_light.position, [20.0, 31.0, 12.0])
        np.testing.assert_allclose(
            default_light.position - target_model.transform.position,
            [5.0, 5.0, 5.0],
        )
        np.testing.assert_allclose(
            target_model.transform.position - camera_position,
            [13.0, 21.0, 6.0],
        )

    def test_star_background_expands_to_cover_telemetry_positions(self):
        scene = Scene()
        scene.create_model("AEHF.obj", "sphere")
        star_model = scene.create_model("星表", "custom")
        star_model.is_star_background = True
        star_model.set_point_cloud(
            np.array(
                [
                    [200.0, 0.0, 0.0],
                    [-200.0, 0.0, 0.0],
                    [0.0, 200.0, 0.0],
                    [0.0, -200.0, 0.0],
                    [0.0, 0.0, 200.0],
                    [0.0, 0.0, -200.0],
                ],
                dtype=np.float32,
            )
        )

        scene.update_telemetry_target(
            (1000.0, 0.0, 0.0),
            (2000.0, 0.0, 0.0),
            reset_reference=True,
        )

        self.assertGreaterEqual(scene._star_background_radius, 1500.0)
        self.assertGreaterEqual(star_model.transform.scale[0] * 200.0, 1500.0)

        scene.camera.transform.position = np.array([0.0, 0.0, 600.0], dtype=np.float32)
        scene.ensure_camera_far_for_star_background()
        self.assertGreaterEqual(
            scene.camera.far,
            600.0 + scene._star_background_radius * 1.25,
        )

        scene.frame_all()
        self.assertAlmostEqual(float(scene.camera.target[0]), 500.0, delta=10.0)

    def test_position_inputs_cover_full_excel_coordinate_range(self):
        model_panel = ModelPanel(Scene())
        camera = Camera()
        camera.position = [0.0, 0.0, 0.0]
        camera.set_target(10.0, 20.0, 5.0)
        camera_panel = CameraPanel(camera)
        required_limit = 39_655_936.0

        self.assertGreaterEqual(model_panel.pos_x.maximum(), required_limit)
        self.assertGreaterEqual(camera_panel.pos_x.maximum(), required_limit)
        self.assertGreaterEqual(camera_panel.target_x.maximum(), required_limit)
        model_panel.close()
        camera_panel.close()

    def test_panels_display_eci_coordinates_and_edit_back_to_local(self):
        scene = Scene()
        target_model = scene.create_model("AEHF.obj", "sphere")
        origin = np.array([1000.0, 2000.0, 3000.0])
        scene.update_telemetry_target(
            origin,
            (1010.0, 2020.0, 3005.0),
            reset_reference=True,
        )

        model_panel = ModelPanel(scene)
        model_panel.current_model = target_model
        model_panel.update_model_params()
        self.assertAlmostEqual(model_panel.pos_x.value(), 1010.0, places=4)
        self.assertAlmostEqual(model_panel.pos_y.value(), 2020.0, places=4)
        model_panel.pos_x.setValue(1012.0)
        self.assertAlmostEqual(
            float(target_model.transform.position[0]),
            12.0,
            places=4,
        )
        model_panel.close()

        camera = Camera()
        camera.position = [0.0, 0.0, 0.0]
        camera.set_target(10.0, 20.0, 5.0)
        camera_panel = CameraPanel(camera)
        camera_panel.update_ui(origin, origin)
        self.assertAlmostEqual(camera_panel.pos_x.value(), 1000.0, places=4)
        self.assertAlmostEqual(camera_panel.target_x.value(), 1010.0, places=4)
        camera_panel.pos_x.setValue(1003.0)
        self.assertAlmostEqual(float(camera_panel.camera.position[0]), 3.0, places=4)
        camera_panel.close()

        light_panel = LightPanel(scene)
        light_panel.update_light_params()
        self.assertAlmostEqual(light_panel.light_pos_x.value(), 1015.0, places=4)
        self.assertAlmostEqual(light_panel.light_pos_y.value(), 2025.0, places=4)
        light_panel.light_pos_x.setValue(1020.0)
        self.assertAlmostEqual(
            float(light_panel.current_light.position[0]),
            20.0,
            places=4,
        )
        light_panel.close()

if __name__ == "__main__":
    unittest.main()
