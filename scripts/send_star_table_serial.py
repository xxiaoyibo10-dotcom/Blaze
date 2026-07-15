"""Send star-table CSV rows through a serial port.

Protocol:
    BEGIN
    ra,dec,mag
    ...
    END
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from PyQt5.QtCore import QIODevice
from PyQt5.QtSerialPort import QSerialPort


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = PROJECT_ROOT / "star_table_data" / "star_mat.csv"


def iter_star_rows(csv_path: Path):
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        for row in reader:
            if len(row) < 3:
                continue

            try:
                ra = float(row[0])
                dec = float(row[1])
                mag = float(row[2])
            except ValueError:
                continue

            yield f"{ra:.8f},{dec:.8f},{mag:.8f}\n"


def write_line(serial: QSerialPort, text: str, timeout_ms: int):
    data = text.encode("utf-8")
    written = serial.write(data)
    if written == -1:
        raise RuntimeError(serial.errorString())
    if not serial.waitForBytesWritten(timeout_ms):
        raise TimeoutError(serial.errorString() or "Timed out writing to serial port")


def send_csv(csv_path: Path, port: str, baud: int, timeout_ms: int, dry_run: bool):
    rows = list(iter_star_rows(csv_path))
    if not rows:
        raise ValueError(f"No valid 3-column rows found in {csv_path}")

    if dry_run:
        print(f"Dry run: {len(rows)} rows from {csv_path}")
        print("First rows:")
        for row in rows[:5]:
            print(row.rstrip())
        return

    serial = QSerialPort()
    serial.setPortName(port)
    serial.setBaudRate(baud)
    serial.setDataBits(QSerialPort.Data8)
    serial.setParity(QSerialPort.NoParity)
    serial.setStopBits(QSerialPort.OneStop)
    serial.setFlowControl(QSerialPort.NoFlowControl)

    if not serial.open(QIODevice.WriteOnly):
        raise RuntimeError(serial.errorString() or f"Could not open {port}")

    try:
        write_line(serial, "BEGIN\n", timeout_ms)
        for row in rows:
            write_line(serial, row, timeout_ms)
        write_line(serial, "END\n", timeout_ms)
    finally:
        serial.close()

    print(f"Sent {len(rows)} rows from {csv_path} to {port} @ {baud}")


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Send star_mat.csv over a serial port.")
    parser.add_argument("--port", default="COM8", help="Serial sender port, default: COM8")
    parser.add_argument("--baud", type=int, default=115200, help="Baud rate, default: 115200")
    parser.add_argument("--file", type=Path, default=DEFAULT_CSV, help="CSV file to send")
    parser.add_argument("--timeout-ms", type=int, default=5000, help="Write timeout")
    parser.add_argument("--dry-run", action="store_true", help="Only parse and preview data")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv or sys.argv[1:])
    send_csv(args.file, args.port, args.baud, args.timeout_ms, args.dry_run)


if __name__ == "__main__":
    main()
