#!/usr/bin/env python3
"""Generate a plot of Minkowski-sum cross-sectional area vs. elevation angle for two aircraft.

Compares two aircraft cross-section image datasets across common elevation angles.
At each elevation angle, all pairwise azimuth combinations are Minkowski-summed to compute
the minimum, average, and maximum cross-sectional area.
"""

from __future__ import annotations

import argparse
from concurrent.futures import as_completed, ProcessPoolExecutor
from dataclasses import dataclass
import os
from pathlib import Path
import time
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

try:
    from cross_sections.add_minkowski import (
        compute_minkowski_area_from_crops,
        crop_mask,
        load_image_mask,
    )
    from cross_sections.find_largest_area import ProgressReporter
except ImportError:
    from add_minkowski import (
        compute_minkowski_area_from_crops,
        crop_mask,
        load_image_mask,
    )
    from find_largest_area import ProgressReporter


VALID_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}


@dataclass
class ElevationImageEntry:
    """Represents a cross-section image with parsed azimuth and elevation angles."""

    filename: str
    path: Path
    azimuth: float
    elevation: float
    crop: np.ndarray
    area_px: int


@dataclass
class ElevationStats:
    """Summary statistics for a single elevation angle."""

    elevation: float
    pair_count: int
    min_area_px: int
    avg_area_px: float
    max_area_px: int
    min_area: float
    avg_area: float
    max_area: float


def load_elevation_images(
    folder_path: str | Path,
    threshold: float = 128.0,
    progress_interval_sec: float = 30.0,
    quiet: bool = False,
) -> dict[float, list[ElevationImageEntry]]:
    """Load and index all cross-section images in a directory grouped by elevation angle.

    Expects filenames formatted as '<azimuth>_<elevation>.png' (e.g. '0_0.png', '45_85.png').

    Args:
        folder_path: Path to folder containing cross-section images.
        threshold: Pixel intensity threshold (0-255) for binarization.
        progress_interval_sec: Seconds between progress status messages.
        quiet: Suppress progress messages if True.

    Returns:
        Dictionary mapping elevation angle (float) to a list of ElevationImageEntry objects.
    """
    folder = Path(folder_path)
    if not folder.exists():
        raise FileNotFoundError(f"Folder not found: {folder}")
    if not folder.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {folder}")

    image_files = sorted(
        [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in VALID_IMAGE_EXTENSIONS]
    )

    if not image_files:
        raise ValueError(f"No supported image files found in {folder}")

    progress = ProgressReporter(
        total=len(image_files),
        description=f"Loading images from {folder.name}",
        interval_sec=progress_interval_sec,
        quiet=quiet,
    )

    by_elevation: dict[float, list[ElevationImageEntry]] = {}

    for img_path in image_files:
        parts = img_path.stem.split("_")
        if len(parts) != 2:
            continue
        try:
            az = float(parts[0])
            el = float(parts[1])
        except ValueError:
            continue

        mask, _ = load_image_mask(img_path, threshold=threshold)
        crop_res = crop_mask(mask)
        if crop_res is None:
            crop = np.zeros((0, 0), dtype=np.float32)
            area_px = 0
        else:
            crop, _ = crop_res
            area_px = int(np.sum(mask))

        entry = ElevationImageEntry(
            filename=img_path.name,
            path=img_path,
            azimuth=az,
            elevation=el,
            crop=crop,
            area_px=area_px,
        )
        by_elevation.setdefault(el, []).append(entry)
        progress.update(1)

    if not by_elevation:
        raise ValueError(
            f"No image files with '<azimuth>_<elevation>' naming pattern found in {folder}"
        )

    return by_elevation


def _eval_elevation_pairs_worker(
    task: tuple[float, list[ElevationImageEntry], list[ElevationImageEntry]],
) -> tuple[float, list[int]]:
    """Worker function to compute all pairwise Minkowski sum areas for a given elevation."""
    elevation, entries1, entries2 = task
    areas: list[int] = []
    for e1 in entries1:
        for e2 in entries2:
            if e1.area_px == 0 or e2.area_px == 0:
                areas.append(0)
            else:
                area = compute_minkowski_area_from_crops(e1.crop, e2.crop)
                areas.append(area)
    return elevation, areas


def compute_elevation_statistics(
    folder1: str | Path,
    folder2: str | Path,
    threshold: float = 128.0,
    scale_mm: float = 1.0,
    unit: str = "m2",
    progress_interval_sec: float = 30.0,
    quiet: bool = False,
    max_workers: int | None = None,
) -> dict[str, Any]:
    """Compute Minkowski sum statistics (min, avg, max) vs. elevation angle for two aircraft.

    Args:
        folder1: Path to first aircraft cross-sections directory.
        folder2: Path to second aircraft cross-sections directory.
        threshold: Binarization threshold.
        scale_mm: Millimeters per pixel (default: 1.0).
        unit: Unit for output area ('m2', 'cm2', 'mm2', 'px').
        progress_interval_sec: Seconds between progress status messages.
        quiet: Suppress progress messages if True.
        max_workers: Worker process count.

    Returns:
        Dictionary containing summary statistics, elevation arrays, and metadata.
    """
    p1 = Path(folder1).resolve()
    p2 = Path(folder2).resolve()

    aircraft1_name = p1.name
    aircraft2_name = p2.name

    by_el1 = load_elevation_images(
        p1,
        threshold=threshold,
        progress_interval_sec=progress_interval_sec,
        quiet=quiet,
    )
    by_el2 = (
        by_el1
        if p1 == p2
        else load_elevation_images(
            p2,
            threshold=threshold,
            progress_interval_sec=progress_interval_sec,
            quiet=quiet,
        )
    )

    common_elevations = sorted(set(by_el1.keys()).intersection(set(by_el2.keys())))
    if not common_elevations:
        raise ValueError(
            f"No matching elevation angles found between '{aircraft1_name}' ({sorted(by_el1.keys())}) "
            f"and '{aircraft2_name}' ({sorted(by_el2.keys())})"
        )

    tasks: list[tuple[float, list[ElevationImageEntry], list[ElevationImageEntry]]] = [
        (el, by_el1[el], by_el2[el]) for el in common_elevations
    ]

    total_pairs = sum(len(by_el1[el]) * len(by_el2[el]) for el in common_elevations)

    progress = ProgressReporter(
        total=total_pairs,
        description="Computing Minkowski sums across elevations",
        interval_sec=progress_interval_sec,
        quiet=quiet,
    )

    workers = max_workers or min(os.cpu_count() or 4, 32)
    raw_results: dict[float, list[int]] = {}

    if workers <= 1 or len(tasks) <= 1:
        for t in tasks:
            el, areas = _eval_elevation_pairs_worker(t)
            raw_results[el] = areas
            progress.update(len(areas))
    else:
        with ProcessPoolExecutor(max_workers=workers) as executor:
            futures = [executor.submit(_eval_elevation_pairs_worker, t) for t in tasks]
            for f in as_completed(futures):
                el, areas = f.result()
                raw_results[el] = areas
                progress.update(len(areas))

    # Unit conversion scale
    if unit == "m2":
        unit_scale = (scale_mm**2) / 1_000_000.0
        unit_label = "m²"
    elif unit == "cm2":
        unit_scale = (scale_mm**2) / 100.0
        unit_label = "cm²"
    elif unit == "mm2":
        unit_scale = scale_mm**2
        unit_label = "mm²"
    elif unit == "px":
        unit_scale = 1.0
        unit_label = "px"
    else:
        raise ValueError(f"Unknown area unit: {unit}. Expected 'm2', 'cm2', 'mm2', or 'px'.")

    elevation_stats_list: list[ElevationStats] = []
    for el in common_elevations:
        areas = raw_results[el]
        min_px = min(areas)
        avg_px = float(np.mean(areas))
        max_px = max(areas)

        elevation_stats_list.append(
            ElevationStats(
                elevation=el,
                pair_count=len(areas),
                min_area_px=min_px,
                avg_area_px=avg_px,
                max_area_px=max_px,
                min_area=min_px * unit_scale,
                avg_area=avg_px * unit_scale,
                max_area=max_px * unit_scale,
            )
        )

    return {
        "folder1": str(p1),
        "folder2": str(p2),
        "aircraft1": aircraft1_name,
        "aircraft2": aircraft2_name,
        "common_elevations": common_elevations,
        "total_pairs": total_pairs,
        "unit": unit,
        "unit_label": unit_label,
        "unit_scale": unit_scale,
        "stats": elevation_stats_list,
        "elevations": np.array([s.elevation for s in elevation_stats_list]),
        "min_areas": np.array([s.min_area for s in elevation_stats_list]),
        "avg_areas": np.array([s.avg_area for s in elevation_stats_list]),
        "max_areas": np.array([s.max_area for s in elevation_stats_list]),
    }


def plot_minkowski_vs_elevation(
    stats_data: dict[str, Any],
    output_path: str | Path | None = None,
    title: str | None = None,
    show: bool = False,
) -> Path | None:
    """Generate and save/display a matplotlib graph of Minkowski-sum area vs. elevation angle.

    Args:
        stats_data: Dictionary returned by compute_elevation_statistics.
        output_path: Optional file path to save the plot image.
        title: Optional custom plot title (default: 'Combined cross-sectional area of <aircraft 1> and <aircraft 2>').
        show: If True, calls plt.show() to display interactively.

    Returns:
        Path to the saved image file if output_path is provided.
    """
    elevations = stats_data["elevations"]
    min_areas = stats_data["min_areas"]
    avg_areas = stats_data["avg_areas"]
    max_areas = stats_data["max_areas"]
    unit_label = stats_data["unit_label"]

    a1 = stats_data["aircraft1"]
    a2 = stats_data["aircraft2"]
    plot_title = title if title is not None else f"Combined cross-sectional area of {a1} and {a2}"

    fig, ax = plt.subplots(figsize=(10, 6), dpi=300)

    # Maximum area line
    ax.plot(
        elevations,
        max_areas,
        label="Maximum area",
        color="#d62728",
        linewidth=2.2,
        marker="o",
        markersize=6,
    )

    # Average area line (faint with low opacity)
    ax.plot(
        elevations,
        avg_areas,
        label="Average area",
        color="#1f77b4",
        linewidth=2.0,
        linestyle="--",
        alpha=0.35,
        marker="s",
        markersize=5,
    )

    # Minimum area line
    ax.plot(
        elevations,
        min_areas,
        label="Minimum area",
        color="#2ca02c",
        linewidth=2.2,
        marker="^",
        markersize=6,
    )

    ax.set_title(plot_title, fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Elevation angle (degrees)", fontsize=12)
    ax.set_ylabel(f"Minkowski-sum area ({unit_label})", fontsize=12)
    ax.set_ylim(bottom=0)

    # Clean ticks matching the dataset
    if len(elevations) <= 15:
        ax.set_xticks(elevations)
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend(fontsize=11, loc="upper left", framealpha=0.9)

    fig.tight_layout()

    saved_path: Path | None = None
    if output_path is not None:
        saved_path = Path(output_path)
        saved_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(saved_path, dpi=300)
    elif not show:
        # Default filename
        saved_path = Path(f"combined_area_{a1}_{a2}.png")
        fig.savefig(saved_path, dpi=300)

    if show:
        plt.show()

    plt.close(fig)
    return saved_path


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a matplotlib graph of Minkowski-sum area vs. elevation angle when comparing two aircraft.",
    )
    parser.add_argument("folder1", type=Path, help="Path to first aircraft cross-sections directory (e.g. cross_sections/x10)")
    parser.add_argument("folder2", type=Path, help="Path to second aircraft cross-sections directory (e.g. cross_sections/hummingbird)")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Path to save the generated plot image (default: combined_area_<aircraft1>_<aircraft2>.png)",
    )
    parser.add_argument(
        "--title",
        type=str,
        default=None,
        help="Custom plot title (default: 'Combined cross-sectional area of <aircraft 1> and <aircraft 2>')",
    )
    parser.add_argument(
        "--unit",
        choices=["m2", "cm2", "mm2", "px"],
        default="m2",
        help="Y-axis area unit: 'm2', 'cm2', 'mm2', or 'px' (default: m2)",
    )
    parser.add_argument(
        "-t",
        "--threshold",
        type=float,
        default=128.0,
        help="Luminance threshold (0-255) for binarizing input images (default: 128.0)",
    )
    parser.add_argument(
        "--scale",
        type=float,
        default=1.0,
        help="Physical length represented by each pixel in millimeters (default: 1.0 mm/pixel)",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Display the plot window interactively",
    )
    parser.add_argument(
        "--progress-interval",
        type=float,
        default=30.0,
        help="Seconds between progress status messages (default: 30.0s)",
    )
    parser.add_argument(
        "-w",
        "--workers",
        type=int,
        default=None,
        help="Number of worker processes for parallel evaluation (default: auto-detected CPU count)",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Suppress console output",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()

    t0 = time.time()
    stats_data = compute_elevation_statistics(
        folder1=args.folder1,
        folder2=args.folder2,
        threshold=args.threshold,
        scale_mm=args.scale,
        unit=args.unit,
        progress_interval_sec=args.progress_interval,
        quiet=args.quiet,
        max_workers=args.workers,
    )

    out_file = plot_minkowski_vs_elevation(
        stats_data=stats_data,
        output_path=args.output,
        title=args.title,
        show=args.show,
    )
    elapsed = time.time() - t0

    if not args.quiet:
        print("============================================================")
        print("  MINKOWSKI-SUM AREA VS. ELEVATION GRAPH GENERATED")
        print("============================================================")
        print(f"Aircraft 1: {stats_data['aircraft1']} ({stats_data['folder1']})")
        print(f"Aircraft 2: {stats_data['aircraft2']} ({stats_data['folder2']})")
        print(f"Elevations evaluated: {len(stats_data['common_elevations'])} angles ({stats_data['total_pairs']} pairs in {elapsed:.2f}s)")
        print("------------------------------------------------------------")
        unit = stats_data["unit_label"]
        for s in stats_data["stats"]:
            print(
                f"  Elevation {s.elevation:4.1f}°: "
                f"Min = {s.min_area:.4f} {unit} | "
                f"Avg = {s.avg_area:.4f} {unit} | "
                f"Max = {s.max_area:.4f} {unit}"
            )
        print("------------------------------------------------------------")
        if out_file:
            print(f"Saved Plot Image: {out_file.resolve()}")
        print("============================================================")


if __name__ == "__main__":
    main()
