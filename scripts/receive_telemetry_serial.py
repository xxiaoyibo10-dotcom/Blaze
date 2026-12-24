"""Receive and validate 119-byte telemetry frames sent by MATLAB send.m."""

from __future__ import annotations

import argparse
import struct
import sys
from dataclasses import dataclass

import serial


FRAME_LENGTH = 119
HEADER = b"\x53\x44"
FOOTER = 0xAA
PAYLOAD_STRUCT = struct.Struct(">f3d3f3d3f4f3f3f")


@dataclass(frozen=True)
class TelemetryFrame:
    time: float
    chaser_position: tuple[float, ...]
    chaser_velocity: tuple[float, ...]
    target_position: tuple[float, ...]
    target_velocity: tuple[float, ...]
    quaternion: tuple[float, ...]
    sun_vector: tuple[float, ...]
    moon_vector: tuple[float, ...]


class TelemetryFrameParser:
    """Accumulate serial bytes and decode complete telemetry frames."""

    def __init__(self):
        self._buffer = bytearray()
        self.discarded_bytes = 0
        self.invalid_tail_count = 0

    def feed(self, data: bytes) -> list[TelemetryFrame]:
        if not data:
            return []

        self._buffer.extend(data)
        frames: list[TelemetryFrame] = []

        while True:
            start = self._buffer.find(HEADER)

            if start < 0:
                if self._buffer.endswith(HEADER[:1]):
                    self.discarded_bytes += max(0, len(self._buffer) - 1)
                    del self._buffer[:-1]
                else:
                    self.discarded_bytes += len(self._buffer)
                    self._buffer.clear()
                break

            if start > 0:
                self.discarded_bytes += start
                del self._buffer[:start]

            if len(self._buffer) < FRAME_LENGTH:
                break

            if self._buffer[FRAME_LENGTH - 1] != FOOTER:
                self.invalid_tail_count += 1
                self.discarded_bytes += 1
                del self._buffer[0]
                continue

            payload = bytes(self._buffer[2 : FRAME_LENGTH - 1])
            values = PAYLOAD_STRUCT.unpack(payload)
            frames.append(
                TelemetryFrame(
                    time=values[0],
                    chaser_position=values[1:4],
                    chaser_velocity=values[4:7],
                    target_position=values[7:10],
                    target_velocity=values[10:13],
                    quaternion=values[13:17],
                    sun_vector=values[17:20],
                    moon_vector=values[20:23],
                )
            )
            del self._buffer[:FRAME_LENGTH]

        return frames


def format_vector(values: tuple[float, ...], precision: int = 3) -> str:
    return "(" + ", ".join(f"{value:.{precision}f}" for value in values) + ")"


def format_frame(index: int, frame: TelemetryFrame) -> str:
    return (
        f"[{index}] t={frame.time:.3f}s | "
        f"tracker_pos={format_vector(frame.chaser_position)} | "
        f"tracker_vel={format_vector(frame.chaser_velocity)} | "
        f"target_pos={format_vector(frame.target_position)} | "
        f"target_vel={format_vector(frame.target_velocity)} | "
        f"q={format_vector(frame.quaternion, 6)} | "
        f"sun={format_vector(frame.sun_vector)} | "
        f"moon={format_vector(frame.moon_vector)}"
    )


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Receive 119-byte telemetry frames from MATLAB send.m."
    )
    parser.add_argument("--port", default="COM6", help="Receiving serial port")
    parser.add_argument("--baud", type=int, default=115200, help="Serial baud rate")
    parser.add_argument("--timeout", type=float, default=0.2, help="Read timeout in seconds")
    parser.add_argument(
        "--max-frames",
        type=int,
        default=100,
        help="Stop after this many frames; default: 100; 0 means run until Ctrl+C",
    )
    return parser.parse_args(argv)


def run_receiver(args) -> int:
    parser = TelemetryFrameParser()
    frame_count = 0
    finished = False

    try:
        with serial.Serial(
            port=args.port,
            baudrate=args.baud,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=args.timeout,
        ) as port:
            stop_message = (
                f"Will stop after {args.max_frames} frames."
                if args.max_frames > 0
                else "Press Ctrl+C to stop."
            )
            print(
                f"Listening on {args.port} at {args.baud} baud. {stop_message}",
                flush=True,
            )

            while not finished:
                chunk = port.read(port.in_waiting or 1)
                if not chunk:
                    continue

                for frame in parser.feed(chunk):
                    frame_count += 1
                    print(format_frame(frame_count, frame), flush=True)

                    if args.max_frames > 0 and frame_count >= args.max_frames:
                        finished = True
                        break
    except KeyboardInterrupt:
        print("\nStopped by user.")
    except serial.SerialException as exc:
        print(f"Serial error: {exc}", file=sys.stderr)
        return 1

    print(
        f"Frames received: {frame_count}; "
        f"discarded bytes: {parser.discarded_bytes}; "
        f"invalid tails: {parser.invalid_tail_count}"
    )
    return 0


def main(argv=None) -> int:
    return run_receiver(parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
