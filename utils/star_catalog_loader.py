"""Load star catalog data from project files."""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import config


STAR_DATA_DIR = Path(__file__).resolve().parent.parent / "star_table_data"
PREFERRED_EXCEL_NAMES = (
    "star_mat.csv",
    "star_table.csv",
    "star_mat.xlsx",
    "star_mat.xls",
    "star_table.xlsx",
    "star_table.xls",
    "新建 Microsoft Excel 工作表.xlsx",
)


def _discover_catalog_candidates() -> list[Path]:
    """Return star catalog files in the order we want to try them."""
    candidates: list[Path] = []
    seen: set[Path] = set()

    for name in PREFERRED_EXCEL_NAMES:
        path = STAR_DATA_DIR / name
        if path.exists():
            candidates.append(path)
            seen.add(path)

    file_patterns = ("*.csv", "*.xlsx", "*.xls")
    discovered_paths: list[Path] = []
    for pattern in file_patterns:
        discovered_paths.extend(STAR_DATA_DIR.glob(pattern))

    for path in sorted(discovered_paths, key=lambda item: item.stat().st_mtime, reverse=True):
        if path not in seen:
            candidates.append(path)
            seen.add(path)

    return candidates


def find_star_catalog_file() -> Path | None:
    """Return the first available star catalog file in the project."""
    for path in _discover_catalog_candidates():
        if path.exists():
            return path
    return None


def load_star_catalog(path: Path | None = None) -> np.ndarray:
    """Load a 3-column star catalog as float32 xyz rows."""
    catalog_path = path or find_star_catalog_file()
    if catalog_path is None:
        raise FileNotFoundError("No star catalog file found in star_table_data.")

    if catalog_path.suffix.lower() == ".csv":
        rows = []
        with catalog_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            for row in reader:
                if len(row) < 3:
                    continue
                rows.append([float(row[0]), float(row[1]), float(row[2])])
        data = np.asarray(rows, dtype=np.float32)
    else:
        from openpyxl import load_workbook

        workbook = load_workbook(catalog_path, read_only=True, data_only=True)
        sheet = workbook[workbook.sheetnames[0]]
        rows = []
        for row in sheet.iter_rows(values_only=True):
            if row is None or len(row) < 3:
                continue
            if row[0] is None or row[1] is None or row[2] is None:
                continue
            rows.append([float(row[0]), float(row[1]), float(row[2])])
        data = np.asarray(rows, dtype=np.float32)

    if data.size == 0:
        raise ValueError(f"Star catalog is empty: {catalog_path}")

    if data.ndim != 2 or data.shape[1] < 3:
        raise ValueError(f"Star catalog must contain at least 3 columns: {catalog_path}")

    return data[:, :3]


def convert_star_catalog_to_points(
    data: np.ndarray,
    radius: float = 12.0,
    max_points: int | None = 60000,
) -> tuple[np.ndarray, np.ndarray]:
    """Convert star catalog columns into displayable 3D points and colors.

    Expected input columns:
    - column 0: right ascension in radians, usually [0, 2*pi]
    - column 1: declination in radians, usually [-pi/2, pi/2]
    - column 2: stellar magnitude
    """
    points = np.asarray(data[:, :3], dtype=np.float32)

    if max_points is not None and len(points) > max_points:
        # Lower stellar magnitude means a brighter star, so keep the brightest subset.
        order = np.argsort(points[:, 2], kind="stable")
        points = points[order[:max_points]]

    ra = points[:, 0]
    dec = points[:, 1]
    mag = points[:, 2]

    x = radius * np.cos(dec) * np.cos(ra)
    y = radius * np.sin(dec)
    z = radius * np.cos(dec) * np.sin(ra)
    xyz = np.column_stack((x, y, z)).astype(np.float32)

    colors = build_star_colors(
        xyz,
        magnitudes=mag,
        mode=config.STAR_COLOR_MODE,
        temperature_range=(config.STAR_TEMPERATURE_MIN_K, config.STAR_TEMPERATURE_MAX_K),
    )
    return xyz, colors


def select_brightest_stars(
    data: np.ndarray,
    max_points: int | None = None,
    magnitude_min: float | None = None,
    magnitude_max: float | None = None,
) -> np.ndarray:
    """Return the magnitude-limited subset, then apply an optional point cap."""
    rows = np.asarray(data, dtype=np.float32)
    if len(rows) == 0:
        return rows

    if magnitude_min is not None or magnitude_max is not None:
        magnitudes = rows[:, 2]
        keep = np.ones(len(rows), dtype=bool)
        if magnitude_min is not None:
            keep &= magnitudes >= float(magnitude_min)
        if magnitude_max is not None:
            keep &= magnitudes <= float(magnitude_max)
        rows = rows[keep]

    if max_points is None or len(rows) <= max_points:
        return rows
    order = np.argsort(rows[:, 2], kind="stable")
    return rows[order[:max_points]]


def build_star_colors(
    points: np.ndarray,
    magnitudes: np.ndarray | None = None,
    mode: str = "temperature",
    temperature_range: tuple[float, float] = (2800, 10000),
) -> np.ndarray:
    """Build configurable star colours.

    Most bundled star tables contain only right ascension, declination and
    magnitude, not a spectral class or B-V colour index.  In that case the
    ``temperature`` mode produces a deterministic *plausible distribution* of
    blackbody-like colours; it does not claim physical colour measurements.
    """
    points = np.asarray(points, dtype=np.float32)
    if points.ndim != 2 or points.shape[1] != 3:
        raise ValueError("Star points must be shaped as (n, 3).")
    if len(points) == 0:
        return np.empty((0, 3), dtype=np.float32)

    mode = mode.lower()
    if mode == "neutral":
        colors = np.full((len(points), 3), 0.95, dtype=np.float32)
    else:
        low, high = sorted(float(value) for value in temperature_range)
        low = max(1000.0, low)
        high = min(40000.0, max(low + 1.0, high))

        # A deterministic hash makes the appearance stable across reloads while
        # avoiding the old, non-physical coordinate-to-RGB mapping.
        seed = np.sin(points @ np.array([12.9898, 78.233, 37.719], dtype=np.float32)) * 43758.5453
        distribution = seed - np.floor(seed)
        if mode == "warm":
            distribution = distribution * 0.55
        elif mode == "cool":
            distribution = 0.45 + distribution * 0.55
        elif mode != "temperature":
            raise ValueError(f"Unsupported star colour mode: {mode}")

        # A squared distribution yields a predominantly warm population with a
        # small number of blue-white stars, close to a natural night-sky look.
        temperatures = low + (high - low) * distribution * distribution
        colors = _temperature_to_rgb(temperatures)

    if magnitudes is not None:
        magnitudes = np.asarray(magnitudes, dtype=np.float32)
        mag_min = float(np.min(magnitudes))
        mag_max = float(np.max(magnitudes))
        span = mag_max - mag_min if mag_max > mag_min else 1.0
        brightness = 1.0 - ((magnitudes - mag_min) / span)
        brightness = 0.45 + 0.55 * np.clip(brightness, 0.0, 1.0)
        colors *= brightness[:, None]

    return np.clip(colors, 0.0, 1.0).astype(np.float32)


def _temperature_to_rgb(temperatures: np.ndarray) -> np.ndarray:
    """Approximate blackbody RGB values for display (temperature in Kelvin)."""
    temp = np.clip(np.asarray(temperatures, dtype=np.float32), 1000.0, 40000.0) / 100.0
    red = np.where(temp <= 66.0, 255.0, 329.698727446 * np.power(np.maximum(temp - 60.0, 1e-6), -0.1332047592))
    green = np.where(
        temp <= 66.0,
        99.4708025861 * np.log(np.maximum(temp, 1e-6)) - 161.1195681661,
        288.1221695283 * np.power(np.maximum(temp - 60.0, 1e-6), -0.0755148492),
    )
    blue = np.where(
        temp >= 66.0,
        255.0,
        np.where(temp <= 19.0, 0.0, 138.5177312231 * np.log(np.maximum(temp - 10.0, 1e-6)) - 305.0447927307),
    )
    return np.column_stack((red, green, blue)).astype(np.float32) / 255.0
