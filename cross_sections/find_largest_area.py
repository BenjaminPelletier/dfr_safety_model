#!/usr/bin/env python3
"""Find the pair of cross-section images between two folders that maximizes or minimizes Minkowski sum area.

Accepts two folders of cross-section images (e.g., hummingbird and x10, or the same folder),
iterates through pairs, computes the Minkowski sum area for each pair, and identifies
the pair producing the largest (or smallest with --min) cross-sectional area.
Displays progress about once every 30 seconds.
"""

from __future__ import annotations

import argparse
from concurrent.futures import as_completed, ProcessPoolExecutor
from dataclasses import dataclass
import math
import os
from pathlib import Path
import time
from typing import Any

import numpy as np
from PIL import Image

try:
    from cross_sections.add_minkowski import (
        compute_minkowski_area_from_crops,
        compute_minkowski_for_images,
        crop_mask,
        load_image_mask,
    )
except ImportError:
    from add_minkowski import (
        compute_minkowski_area_from_crops,
        compute_minkowski_for_images,
        crop_mask,
        load_image_mask,
    )


VALID_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}


class ProgressReporter:
    """Tracks and reports progress periodically (e.g. every 30 seconds)."""

    def __init__(
        self,
        total: int,
        description: str = "Evaluating pairs",
        interval_sec: float = 30.0,
        quiet: bool = False,
    ) -> None:
        self.total = total
        self.description = description
        self.interval_sec = interval_sec
        self.quiet = quiet
        self.completed = 0
        self.start_time = time.time()
        self.last_report_time = self.start_time

    def update(self, count: int = 1, extra_info: str | None = None) -> None:
        """Increment progress counter and print status message if interval has elapsed."""
        self.completed += count
        now = time.time()
        if not self.quiet and (now - self.last_report_time >= self.interval_sec):
            elapsed = now - self.start_time
            pct = (self.completed / self.total * 100.0) if self.total > 0 else 100.0
            rate = (self.completed / elapsed) if elapsed > 0 else 0.0
            info_str = f" | {extra_info}" if extra_info else ""
            print(
                f"[Progress] {self.description}: {self.completed:,} / {self.total:,} ({pct:.1f}%) "
                f"| Elapsed: {elapsed:.1f}s ({rate:.1f} items/s){info_str}",
                flush=True,
            )
            self.last_report_time = now


@dataclass
class ImageEntry:
    """Represents a preloaded and cropped cross-section image."""

    filename: str
    path: Path
    crop: np.ndarray
    area_px: int
    crop_coarse: np.ndarray | None = None


def _downsample_crop(crop: np.ndarray, factor: int = 4) -> np.ndarray:
    """Downsample a cropped binary float array for fast coarse evaluation."""
    if crop.size == 0:
        return np.zeros((0, 0), dtype=np.float32)
    h_new = max(1, crop.shape[0] // factor)
    w_new = max(1, crop.shape[1] // factor)
    img = Image.fromarray((crop * 255).astype(np.uint8))
    img_down = img.resize((w_new, h_new), Image.Resampling.BOX)
    return (np.asarray(img_down) >= 64).astype(np.float32)


def load_folder_images(
    folder_path: str | Path,
    threshold: float = 128.0,
    downsample_factor: int = 4,
    progress_interval_sec: float = 30.0,
    quiet: bool = False,
) -> list[ImageEntry]:
    """Load and preprocess all image files in a directory.

    Args:
        folder_path: Path to the directory containing cross-section images.
        threshold: Pixel intensity threshold (0-255) for binarization.
        downsample_factor: Factor for downsampling coarse representations.
        progress_interval_sec: Seconds between progress status messages (default: 30.0s).
        quiet: Suppress progress messages if True.

    Returns:
        List of ImageEntry objects sorted by filename.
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

    entries: list[ImageEntry] = []
    for img_path in image_files:
        mask, _ = load_image_mask(img_path, threshold=threshold)
        crop_res = crop_mask(mask)
        if crop_res is None:
            crop = np.zeros((0, 0), dtype=np.float32)
            area_px = 0
            crop_coarse = np.zeros((0, 0), dtype=np.float32)
        else:
            crop, _ = crop_res
            area_px = int(np.sum(mask))
            crop_coarse = _downsample_crop(crop, factor=downsample_factor)

        entries.append(
            ImageEntry(
                filename=img_path.name,
                path=img_path,
                crop=crop,
                area_px=area_px,
                crop_coarse=crop_coarse,
            )
        )
        progress.update(1)

    return entries


def _eval_coarse_row(
    row_task: tuple[int, np.ndarray, list[tuple[int, np.ndarray]]],
) -> tuple[int, list[tuple[int, int, int]]]:
    """Worker task to evaluate coarse Minkowski sum areas for one row.

    Returns:
        (row_count, list_of_scores)
    """
    i, crop1, candidates2 = row_task
    count = len(candidates2)
    if crop1.size == 0:
        return count, []

    scores: list[tuple[int, int, int]] = []
    for j, crop2 in candidates2:
        if crop2.size == 0:
            continue
        area = compute_minkowski_area_from_crops(crop1, crop2)
        scores.append((area, i, j))
    return count, scores


def _eval_exact_row(
    task: tuple[ImageEntry, list[ImageEntry], bool],
) -> tuple[int, tuple[ImageEntry, ImageEntry, int] | None]:
    """Worker task to compute exact full-resolution Minkowski sum for a row of candidates.

    Args:
        task: (entry1, candidates2, find_min)

    Returns:
        (pair_count, best_row_result)
    """
    entry1, candidates2, find_min = task
    count = len(candidates2)
    if not candidates2 or entry1.area_px == 0:
        if candidates2:
            return count, (entry1, candidates2[0], 0)
        return count, None

    best_area = math.inf if find_min else -1
    best_entry2 = candidates2[0]

    for entry2 in candidates2:
        if entry2.area_px == 0:
            area = 0
        else:
            area = compute_minkowski_area_from_crops(entry1.crop, entry2.crop)

        if find_min:
            if area < best_area:
                best_area = area
                best_entry2 = entry2
        else:
            if area > best_area:
                best_area = area
                best_entry2 = entry2

    return count, (entry1, best_entry2, int(best_area))


def _eval_fine_pair(
    pair_task: tuple[ImageEntry, ImageEntry],
) -> tuple[ImageEntry, ImageEntry, int]:
    """Worker task to compute exact full-resolution Minkowski sum area for a pair."""
    entry1, entry2 = pair_task
    if entry1.area_px == 0 or entry2.area_px == 0:
        return entry1, entry2, 0
    area = compute_minkowski_area_from_crops(entry1.crop, entry2.crop)
    return entry1, entry2, area


def find_largest_minkowski_pair(
    images1: list[ImageEntry],
    images2: list[ImageEntry],
    same_folder: bool = False,
    exact: bool = False,
    find_min: bool = False,
    top_k_coarse: int = 100,
    progress_interval_sec: float = 30.0,
    quiet: bool = False,
    max_workers: int | None = None,
) -> dict[str, Any]:
    """Find the pair of images (one from images1, one from images2) with extreme (max or min) Minkowski sum area.

    Uses a fast coarse-to-fine strategy:
    1. Coarse evaluation across all pairs using 4x downsampled crops (~2 seconds for 20k pairs).
    2. Exact evaluation at full resolution on the top candidate pairs.
    Displays progress status messages periodically (default: every 30 seconds).

    Args:
        images1: Preloaded list of ImageEntry items for folder 1.
        images2: Preloaded list of ImageEntry items for folder 2.
        same_folder: If True, only unordered pairs (i <= j) are evaluated since A ⊕ B = B ⊕ A.
        exact: If True, skips coarse screening and evaluates all pairs at full resolution.
        find_min: If True, searches for minimum area; otherwise searches for maximum area.
        top_k_coarse: Number of top coarse candidate pairs to refine at full resolution.
        progress_interval_sec: Seconds between progress status messages (default: 30.0s).
        quiet: Suppress progress messages if True.
        max_workers: Number of worker processes to use (defaults to CPU count).

    Returns:
        Dictionary containing the best pair, areas, total pairs evaluated, and runtime.
    """
    t0 = time.time()
    n1 = len(images1)
    n2 = len(images2)
    total_pairs = (n1 * (n1 + 1) // 2) if same_folder else (n1 * n2)

    workers = max_workers or min(os.cpu_count() or 4, 32)
    comparator = min if find_min else max

    if exact or total_pairs <= 50:
        # Full exact evaluation
        exact_tasks: list[tuple[ImageEntry, list[ImageEntry], bool]] = []
        for i in range(n1):
            j_start = i if same_folder else 0
            exact_tasks.append((images1[i], images2[j_start:], find_min))

        progress = ProgressReporter(
            total=total_pairs,
            description="Evaluating pairs (exact)",
            interval_sec=progress_interval_sec,
            quiet=quiet,
        )

        valid_results: list[tuple[ImageEntry, ImageEntry, int]] = []
        if workers <= 1:
            for task in exact_tasks:
                cnt, res = _eval_exact_row(task)
                if res is not None:
                    valid_results.append(res)
                progress.update(cnt)
        else:
            with ProcessPoolExecutor(max_workers=workers) as executor:
                futures = [executor.submit(_eval_exact_row, t) for t in exact_tasks]
                for f in as_completed(futures):
                    cnt, res = f.result()
                    if res is not None:
                        valid_results.append(res)
                    progress.update(cnt)

        if not valid_results:
            raise RuntimeError("No valid image pairs could be evaluated.")

        best_entry1, best_entry2, best_area_px = comparator(valid_results, key=lambda x: x[2])
    else:
        # 1. Coarse stage
        coarse_tasks: list[tuple[int, np.ndarray, list[tuple[int, np.ndarray]]]] = []
        for i in range(n1):
            c1 = images1[i].crop_coarse if images1[i].crop_coarse is not None else images1[i].crop
            j_start = i if same_folder else 0
            c2_list = [
                (j, images2[j].crop_coarse if images2[j].crop_coarse is not None else images2[j].crop)
                for j in range(j_start, n2)
            ]
            coarse_tasks.append((i, c1, c2_list))

        progress_coarse = ProgressReporter(
            total=total_pairs,
            description="Evaluating candidate pairs (coarse)",
            interval_sec=progress_interval_sec,
            quiet=quiet,
        )

        all_coarse_scores: list[tuple[int, int, int]] = []
        if workers <= 1:
            for task in coarse_tasks:
                cnt, batch = _eval_coarse_row(task)
                all_coarse_scores.extend(batch)
                progress_coarse.update(cnt)
        else:
            with ProcessPoolExecutor(max_workers=workers) as executor:
                futures = [executor.submit(_eval_coarse_row, t) for t in coarse_tasks]
                for f in as_completed(futures):
                    cnt, batch = f.result()
                    all_coarse_scores.extend(batch)
                    progress_coarse.update(cnt)

        if not all_coarse_scores:
            raise RuntimeError("No valid pairs found during evaluation.")

        # Sort: ascending if find_min else descending
        all_coarse_scores.sort(reverse=not find_min, key=lambda x: x[0])

        # 2. Fine stage
        refine_candidates = all_coarse_scores[: min(len(all_coarse_scores), top_k_coarse)]
        fine_tasks = [(images1[i], images2[j]) for _, i, j in refine_candidates]

        progress_fine = ProgressReporter(
            total=len(fine_tasks),
            description="Refining top candidate pairs (fine)",
            interval_sec=progress_interval_sec,
            quiet=quiet,
        )

        fine_results: list[tuple[ImageEntry, ImageEntry, int]] = []
        if workers <= 1:
            for task in fine_tasks:
                res = _eval_fine_pair(task)
                fine_results.append(res)
                progress_fine.update(1)
        else:
            with ProcessPoolExecutor(max_workers=workers) as executor:
                futures = [executor.submit(_eval_fine_pair, t) for t in fine_tasks]
                for f in as_completed(futures):
                    res = f.result()
                    fine_results.append(res)
                    progress_fine.update(1)

        best_entry1, best_entry2, best_area_px = comparator(fine_results, key=lambda x: x[2])

    elapsed_sec = time.time() - t0

    return {
        "best_image1": best_entry1,
        "best_image2": best_entry2,
        "best_minkowski_area_px": best_area_px,
        "max_minkowski_area_px": best_area_px,  # Backwards compatibility
        "min_minkowski_area_px": best_area_px,  # Backwards compatibility
        "total_pairs": total_pairs,
        "elapsed_seconds": elapsed_sec,
        "same_folder": same_folder,
        "find_min": find_min,
    }


def find_largest_area(
    folder1: str | Path,
    folder2: str | Path,
    threshold: float = 128.0,
    scale_mm: float = 1.0,
    output_path: str | Path | None = None,
    canvas_mode: str = "fit",
    exact: bool = False,
    find_min: bool = False,
    progress_interval_sec: float = 30.0,
    quiet: bool = False,
    max_workers: int | None = None,
) -> dict[str, Any]:
    """High-level function to find the extreme (largest or smallest) Minkowski sum pair between two folders.

    Args:
        folder1: Path to first folder.
        folder2: Path to second folder.
        threshold: Pixel threshold for binarization (default: 128.0).
        scale_mm: Millimeters per pixel (default: 1.0).
        output_path: Optional path to save the resulting Minkowski sum image.
        canvas_mode: Canvas mode if saving output image ('fit', 'same', 'tight').
        exact: Force full brute-force without coarse pre-filtering.
        find_min: If True, search for minimum area; otherwise search for maximum area.
        progress_interval_sec: Seconds between progress status messages (default: 30.0s).
        quiet: Suppress progress and informational messages if True.
        max_workers: Number of worker processes.

    Returns:
        Comprehensive results dictionary with physical measurements and metadata.
    """
    p1 = Path(folder1).resolve()
    p2 = Path(folder2).resolve()
    same_folder = p1 == p2

    images1 = load_folder_images(
        p1,
        threshold=threshold,
        progress_interval_sec=progress_interval_sec,
        quiet=quiet,
    )
    images2 = (
        images1
        if same_folder
        else load_folder_images(
            p2,
            threshold=threshold,
            progress_interval_sec=progress_interval_sec,
            quiet=quiet,
        )
    )

    result = find_largest_minkowski_pair(
        images1=images1,
        images2=images2,
        same_folder=same_folder,
        exact=exact,
        find_min=find_min,
        progress_interval_sec=progress_interval_sec,
        quiet=quiet,
        max_workers=max_workers,
    )

    best1: ImageEntry = result["best_image1"]
    best2: ImageEntry = result["best_image2"]
    best_area_px = result["best_minkowski_area_px"]

    # Compute physical measurements
    area1_px = best1.area_px
    area1_mm2 = area1_px * (scale_mm**2)
    area1_cm2 = area1_mm2 / 100.0
    area1_m2 = area1_mm2 / 1_000_000.0

    area2_px = best2.area_px
    area2_mm2 = area2_px * (scale_mm**2)
    area2_cm2 = area2_mm2 / 100.0
    area2_m2 = area2_mm2 / 1_000_000.0

    best_area_mm2 = best_area_px * (scale_mm**2)
    best_area_cm2 = best_area_mm2 / 100.0
    best_area_m2 = best_area_mm2 / 1_000_000.0

    target = "min" if find_min else "max"

    result.update(
        {
            "target": target,
            "folder1": str(p1),
            "folder2": str(p2),
            "image1_path": str(best1.path),
            "image2_path": str(best2.path),
            "image1_filename": best1.filename,
            "image2_filename": best2.filename,
            "scale_mm": scale_mm,
            "image1_area_px": area1_px,
            "image1_area_mm2": area1_mm2,
            "image1_area_cm2": area1_cm2,
            "image1_area_m2": area1_m2,
            "image2_area_px": area2_px,
            "image2_area_mm2": area2_mm2,
            "image2_area_cm2": area2_cm2,
            "image2_area_m2": area2_m2,
            "best_minkowski_area_mm2": best_area_mm2,
            "best_minkowski_area_cm2": best_area_cm2,
            "best_minkowski_area_m2": best_area_m2,
            # Backwards compatibility aliases
            "max_minkowski_area_mm2": best_area_mm2,
            "max_minkowski_area_cm2": best_area_cm2,
            "max_minkowski_area_m2": best_area_m2,
            "min_minkowski_area_mm2": best_area_mm2,
            "min_minkowski_area_cm2": best_area_cm2,
            "min_minkowski_area_m2": best_area_m2,
        }
    )

    if output_path is not None:
        out_meta = compute_minkowski_for_images(
            image1_path=best1.path,
            image2_path=best2.path,
            output_path=output_path,
            threshold=threshold,
            canvas_mode=canvas_mode,
            pixel_scale_mm=scale_mm,
        )
        result["output_image_metadata"] = out_meta
        result["output_image_path"] = str(output_path)

    return result


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Find the pair of cross-section images between two folders with the largest (or smallest) Minkowski sum area.",
    )
    parser.add_argument("folder1", type=Path, help="Path to first folder of cross-section images")
    parser.add_argument("folder2", type=Path, help="Path to second folder of cross-section images (can be the same)")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Optional path to write the Minkowski sum image for the extreme area pair",
    )
    parser.add_argument(
        "--min",
        "--find-min",
        dest="find_min",
        action="store_true",
        help="Find the pair with the minimum (smallest) Minkowski sum area instead of maximum",
    )
    parser.add_argument(
        "-t",
        "--threshold",
        type=float,
        default=128.0,
        help="Luminance threshold (0-255) for binarizing input images (default: 128.0)",
    )
    parser.add_argument(
        "-m",
        "--canvas-mode",
        choices=["fit", "same", "tight"],
        default="fit",
        help="Canvas mode when writing output image (default: fit)",
    )
    parser.add_argument(
        "--scale",
        type=float,
        default=1.0,
        help="Physical length represented by each pixel in millimeters (default: 1.0 mm/pixel)",
    )
    parser.add_argument(
        "--progress-interval",
        type=float,
        default=30.0,
        help="Seconds between progress status messages (default: 30.0s)",
    )
    parser.add_argument(
        "--exact",
        action="store_true",
        help="Disable coarse pre-filtering and run exhaustive brute-force at full resolution",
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
        help="Suppress console progress and summary output",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()

    res = find_largest_area(
        folder1=args.folder1,
        folder2=args.folder2,
        threshold=args.threshold,
        scale_mm=args.scale,
        output_path=args.output,
        canvas_mode=args.canvas_mode,
        exact=args.exact,
        find_min=args.find_min,
        progress_interval_sec=args.progress_interval,
        quiet=args.quiet,
        max_workers=args.workers,
    )

    if not args.quiet:
        label = "SMALLEST" if res["target"] == "min" else "LARGEST"
        area_label = "Smallest" if res["target"] == "min" else "Largest"
        print("============================================================")
        print(f"  {label} MINKOWSKI SUM CROSS SECTION FOUND")
        print("============================================================")
        print(f"Folder 1: {res['folder1']}")
        print(f"Folder 2: {res['folder2']}")
        print(f"Evaluated: {res['total_pairs']} pairs in {res['elapsed_seconds']:.2f} seconds")
        print("------------------------------------------------------------")
        print(
            f"Image 1: {res['image1_filename']} ({res['image1_area_px']} px / "
            f"{res['image1_area_m2']:.6f} m² / {res['image1_area_cm2']:.2f} cm²)"
        )
        print(f"  Path: {res['image1_path']}")
        print(
            f"Image 2: {res['image2_filename']} ({res['image2_area_px']} px / "
            f"{res['image2_area_m2']:.6f} m² / {res['image2_area_cm2']:.2f} cm²)"
        )
        print(f"  Path: {res['image2_path']}")
        print("------------------------------------------------------------")
        print(
            f"{area_label} Minkowski Sum Area: {res['best_minkowski_area_px']} px "
            f"({res['best_minkowski_area_m2']:.6f} m² / {res['best_minkowski_area_cm2']:.2f} cm²)"
        )
        if "output_image_path" in res:
            out_meta = res["output_image_metadata"]
            print(f"Saved Output Image: {res['output_image_path']}")
            print(f"  Dimensions: {out_meta['width_mm']:.1f} mm (W) x {out_meta['height_mm']:.1f} mm (H)")
            print(f"  Canvas Size: {out_meta['canvas_width']} x {out_meta['canvas_height']} px")
        print("============================================================")


if __name__ == "__main__":
    main()
