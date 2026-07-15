"""Serial receiver for star-catalog point data."""

from __future__ import annotations

import json
import re

import numpy as np
from PyQt5.QtCore import QObject, QIODevice, pyqtSignal
from PyQt5.QtSerialPort import QSerialPort, QSerialPortInfo


class SerialStarReceiver(QObject):
    """Receive line-based star data from a serial port."""

    status_changed = pyqtSignal(str)
    rows_changed = pyqtSignal(int)
    frame_ready = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.serial = QSerialPort(self)
        self.serial.readyRead.connect(self._read_available)
        self.serial.errorOccurred.connect(self._on_serial_error)

        self._buffer = bytearray()
        self._rows: list[list[float]] = []
        self._max_rows = 1_000_000

    @staticmethod
    def available_ports() -> list[tuple[str, str]]:
        ports = []
        for info in QSerialPortInfo.availablePorts():
            label_parts = [info.portName()]
            if info.description():
                label_parts.append(info.description())
            ports.append((info.portName(), " - ".join(label_parts)))
        return ports

    @property
    def is_open(self) -> bool:
        return self.serial.isOpen()

    @property
    def row_count(self) -> int:
        return len(self._rows)

    def set_max_rows(self, max_rows: int):
        self._max_rows = max(1, int(max_rows))
        if len(self._rows) > self._max_rows:
            self._rows = self._rows[-self._max_rows :]
            self.rows_changed.emit(len(self._rows))

    def open_port(self, port_name: str, baud_rate: int) -> bool:
        if self.serial.isOpen():
            self.serial.close()

        self.serial.setPortName(port_name)
        self.serial.setBaudRate(int(baud_rate))
        self.serial.setDataBits(QSerialPort.Data8)
        self.serial.setParity(QSerialPort.NoParity)
        self.serial.setStopBits(QSerialPort.OneStop)
        self.serial.setFlowControl(QSerialPort.NoFlowControl)

        if not self.serial.open(QIODevice.ReadOnly):
            message = self.serial.errorString() or f"Failed to open {port_name}"
            self.error.emit(message)
            return False

        self.status_changed.emit(f"Connected to {port_name} @ {baud_rate}")
        return True

    def close_port(self):
        if self.serial.isOpen():
            port_name = self.serial.portName()
            self.serial.close()
            self.status_changed.emit(f"Disconnected from {port_name}")

    def clear(self):
        self._buffer.clear()
        self._rows.clear()
        self.rows_changed.emit(0)
        self.status_changed.emit("Serial star buffer cleared")

    def rows_as_array(self) -> np.ndarray:
        if not self._rows:
            return np.empty((0, 3), dtype=np.float32)
        return np.asarray(self._rows, dtype=np.float32)

    def emit_current_frame(self):
        data = self.rows_as_array()
        if len(data) == 0:
            self.error.emit("No serial star data has been received yet.")
            return
        self.frame_ready.emit(data)

    def _read_available(self):
        chunk = bytes(self.serial.readAll())
        if not chunk:
            return

        self._buffer.extend(chunk.replace(b"\r", b"\n"))
        while b"\n" in self._buffer:
            raw_line, _, rest = self._buffer.partition(b"\n")
            self._buffer = bytearray(rest)
            line = raw_line.decode("utf-8", errors="replace").strip()
            if line:
                self._handle_line(line)

    def _handle_line(self, line: str):
        command = line.strip().upper()
        if command in {"BEGIN", "START", "CLEAR"}:
            self.clear()
            return
        if command in {"END", "DONE", "FINISH"}:
            self.emit_current_frame()
            return

        try:
            parsed_rows = self._parse_rows(line)
        except ValueError as exc:
            self.error.emit(str(exc))
            return

        if not parsed_rows:
            return

        self._rows.extend(parsed_rows)
        if len(self._rows) > self._max_rows:
            self._rows = self._rows[-self._max_rows :]
        self.rows_changed.emit(len(self._rows))

    def _parse_rows(self, line: str) -> list[list[float]]:
        if line.startswith("#") or line.startswith("//"):
            return []

        if line[0] in "[{":
            return self._parse_json_rows(line)

        numbers = self._numbers_from_text(line)
        if len(numbers) < 3:
            raise ValueError(f"Cannot parse serial star row: {line}")

        if len(numbers) == 3:
            return [numbers]

        if len(numbers) % 3 == 0:
            return [numbers[index : index + 3] for index in range(0, len(numbers), 3)]

        return [numbers[-3:]]

    def _parse_json_rows(self, line: str) -> list[list[float]]:
        try:
            payload = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON serial star row: {exc}") from exc
        return self._rows_from_json(payload)

    def _rows_from_json(self, payload) -> list[list[float]]:
        if isinstance(payload, dict):
            for key in ("rows", "stars", "points", "data"):
                if key in payload:
                    return self._rows_from_json(payload[key])

            row = self._row_from_mapping(payload)
            return [row] if row is not None else []

        if isinstance(payload, (list, tuple)):
            if not payload:
                return []
            if all(isinstance(value, (int, float)) for value in payload):
                if len(payload) < 3:
                    return []
                return [[float(payload[0]), float(payload[1]), float(payload[2])]]

            rows: list[list[float]] = []
            for item in payload:
                rows.extend(self._rows_from_json(item))
            return rows

        return []

    @staticmethod
    def _row_from_mapping(payload: dict) -> list[float] | None:
        first = SerialStarReceiver._first_mapping_value(
            payload, ("ra", "right_ascension", "alpha", "x")
        )
        second = SerialStarReceiver._first_mapping_value(
            payload, ("dec", "declination", "delta", "y")
        )
        third = SerialStarReceiver._first_mapping_value(
            payload, ("mag", "magnitude", "brightness", "z")
        )
        if first is None or second is None or third is None:
            return None
        return [float(first), float(second), float(third)]

    @staticmethod
    def _first_mapping_value(payload: dict, names: tuple[str, ...]):
        lower_map = {str(key).lower(): value for key, value in payload.items()}
        for name in names:
            if name in lower_map:
                return lower_map[name]
        return None

    @staticmethod
    def _numbers_from_text(line: str) -> list[float]:
        values = []
        for token in re.split(r"[,;\s]+", line.strip()):
            if not token:
                continue
            try:
                values.append(float(token))
            except ValueError:
                continue
        return values

    def _on_serial_error(self, error_code):
        if error_code == QSerialPort.NoError:
            return

        message = self.serial.errorString()
        if message:
            self.error.emit(message)

        if error_code == QSerialPort.ResourceError and self.serial.isOpen():
            self.serial.close()
            self.status_changed.emit("Serial port closed after a resource error")
