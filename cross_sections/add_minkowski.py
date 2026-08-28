#!/usr/bin/env python3
"""Compute the Minkowski sum of two 2D cross-section images.

Given two silhouette cross sections (such as those from x10 and hummingbird),
this script computes their Minkowski sum A ⊕ B, representing the collision
cross section for airspace risk modeling.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image
from scipy.signal import fftconvolve


def load_image_mask(
    image_path: str | Path,
    threshold: float = 128.0,
) -> tuple[np.ndarray, tuple[float, float]]:
    """Load an image file and convert it into a boolean mask.

    Args:
        image_path: Path to the image file.
        threshold: Intensity threshold (0-255) to classify foreground pixels.

    Returns:
        A tuple of (mask, (origin_x, origin_y)), where mask is a 2D boolean array
        and origin is the default geometric center ((width - 1) / 2.0, (height - 1) / 2.0).
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Input image not found: {path}")

    with Image.open(path) as img:
        # Convert to grayscale luminance
        gray = img.convert("L")
        arr = np.asarray(gray)

    mask = arr >= threshold
    h, w = mask.shape
    origin = ((w - 1) / 2.0, (h - 1) / 2.0)
    return mask, origin


def crop_mask(mask: np.ndarray) -> tuple[np.ndarray, tuple[int, int, int, int]] | None:
    """Crop a boolean mask to its foreground bounding box.

    Args:
        mask: 2D boolean array.

    Returns:
        (cropped_float32_array, (ymin, ymax, xmin, xmax)) or None if mask has no foreground.
    """
    coords = np.argwhere(mask)
    if len(coords) == 0:
        return None
    ymin, xmin = coords.min(axis=0)
    ymax, xmax = coords.max(axis=0)
    crop = mask[ymin : ymax + 1, xmin : xmax + 1].astype(np.float32)
    return crop, (int(ymin), int(ymax), int(xmin), int(xmax))


def compute_minkowski_area_from_crops(crop1: np.ndarray, crop2: np.ndarray) -> int:
    """Compute the Minkowski sum area in pixels from two pre-cropped float32 arrays.

    Args:
        crop1: 2D float32 array (foreground=1.0).
        crop2: 2D float32 array (foreground=1.0).

    Returns:
        The total number of non-zero pixels in the Minkowski sum.
    """
    if crop1.size == 0 or crop2.size == 0:
        return 0
    conv = fftconvolve(crop1, crop2, mode="full")
    return int(np.sum(conv > 0.5))


def minkowski_sum(
    mask1: np.ndarray,
    mask2: np.ndarray,
    origin1: tuple[float, float] | None = None,
    origin2: tuple[float, float] | None = None,
    canvas_mode: str = "fit",
    canvas_size: tuple[int, int] | None = None,
    padding: int = 10,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Compute the Minkowski sum of two binary masks using FFT convolution.

    Args:
        mask1: 2D boolean array for shape 1.
        mask2: 2D boolean array for shape 2.
        origin1: (x, y) coordinates of the origin in mask1. Defaults to center of mask1.
        origin2: (x, y) coordinates of the origin in mask2. Defaults to center of mask2.
        canvas_mode: Placement mode for output canvas ('fit', 'same', 'tight', 'custom').
        canvas_size: (width, height) of output canvas when canvas_mode is 'custom' or specified.
        padding: Padding in pixels added around the bounding box in 'fit' or 'tight' modes.

    Returns:
        A tuple of (output_mask, metadata_dict).
    """
    h1, w1 = mask1.shape
    h2, w2 = mask2.shape

    if origin1 is None:
        origin1 = ((w1 - 1) / 2.0, (h1 - 1) / 2.0)
    if origin2 is None:
        origin2 = ((w2 - 1) / 2.0, (h2 - 1) / 2.0)

    x0_1, y0_1 = origin1
    x0_2, y0_2 = origin2

    crop_res1 = crop_mask(mask1)
    crop_res2 = crop_mask(mask2)

    area1_px = int(np.sum(mask1))
    area2_px = int(np.sum(mask2))

    if crop_res1 is None or crop_res2 is None:
        # One or both shapes are empty
        out_w = canvas_size[0] if canvas_size else w1
        out_h = canvas_size[1] if canvas_size else h1
        out_mask = np.zeros((out_h, out_w), dtype=bool)
        meta = {
            "mask1_area_px": area1_px,
            "mask2_area_px": area2_px,
            "minkowski_area_px": 0,
            "width_px": 0,
            "height_px": 0,
            "canvas_width": out_w,
            "canvas_height": out_h,
            "origin_out": ((out_w - 1) / 2.0, (out_h - 1) / 2.0),
        }
        return out_mask, meta

    crop1, (ymin1, ymax1, xmin1, xmax1) = crop_res1
    crop2, (ymin2, ymax2, xmin2, xmax2) = crop_res2

    # Full convolution of binary indicator arrays represents the Minkowski sum support
    conv = fftconvolve(crop1, crop2, mode="full")
    conv_mask = conv > 0.5

    # Coordinates of non-zero elements in convolution
    nz = np.argwhere(conv_mask)
    j_min, i_min = nz.min(axis=0)
    j_max, i_max = nz.max(axis=0)

    # Relative spatial offsets from combined origin (0, 0)
    # y_full = ymin1 + ymin2 + j, r_y = y_full - (y0_1 + y0_2)
    # x_full = xmin1 + xmin2 + i, r_x = x_full - (x0_1 + x0_2)
    y_full_min = ymin1 + ymin2 + j_min
    y_full_max = ymin1 + ymin2 + j_max
    x_full_min = xmin1 + xmin2 + i_min
    x_full_max = xmin1 + xmin2 + i_max

    r_y_min = y_full_min - (y0_1 + y0_2)
    r_y_max = y_full_max - (y0_1 + y0_2)
    r_x_min = x_full_min - (x0_1 + x0_2)
    r_x_max = x_full_max - (x0_1 + x0_2)

    minkowski_height = int(r_y_max - r_y_min + 1)
    minkowski_width = int(r_x_max - r_x_min + 1)
    minkowski_area_px = int(len(nz))

    # Determine canvas dimensions and origin
    if canvas_size is not None:
        out_w, out_h = canvas_size
        out_x0 = (out_w - 1) / 2.0
        out_y0 = (out_h - 1) / 2.0
    elif canvas_mode in ("fit", "full"):
        # Large enough canvas centered at origin so nothing is clipped
        max_extent_y = max(abs(r_y_min), abs(r_y_max))
        max_extent_x = max(abs(r_x_min), abs(r_x_max))
        half_h = math.ceil(max_extent_y) + padding
        half_w = math.ceil(max_extent_x) + padding
        out_h = 2 * half_h + 1
        out_w = 2 * half_w + 1
        out_x0 = float(half_w)
        out_y0 = float(half_h)
    elif canvas_mode == "tight":
        out_h = minkowski_height + 2 * padding
        out_w = minkowski_width + 2 * padding
        out_y0 = padding - r_y_min
        out_x0 = padding - r_x_min
    elif canvas_mode == "same":
        out_h, out_w = h1, w1
        out_x0, out_y0 = x0_1, y0_1
    else:
        raise ValueError(f"Unknown canvas_mode: {canvas_mode}")

    # Build output canvas
    out_mask = np.zeros((out_h, out_w), dtype=bool)

    # Destination bounding box in output canvas:
    # dst_y = (ymin1 + ymin2 + j) - (y0_1 + y0_2) + out_y0
    dst_y_min = int(round((ymin1 + ymin2) - (y0_1 + y0_2) + out_y0))
    dst_x_min = int(round((xmin1 + xmin2) - (x0_1 + x0_2) + out_x0))
    dst_y_max = dst_y_min + conv_mask.shape[0]
    dst_x_max = dst_x_min + conv_mask.shape[1]

    # Clip to canvas boundaries
    c_dst_ymin = max(0, dst_y_min)
    c_dst_ymax = min(out_h, dst_y_max)
    c_dst_xmin = max(0, dst_x_min)
    c_dst_xmax = min(out_w, dst_x_max)

    src_ymin = c_dst_ymin - dst_y_min
    src_ymax = src_ymin + (c_dst_ymax - c_dst_ymin)
    src_xmin = c_dst_xmin - dst_x_min
    src_xmax = src_xmin + (c_dst_xmax - c_dst_xmin)

    if c_dst_ymax > c_dst_ymin and c_dst_xmax > c_dst_xmin:
        out_mask[c_dst_ymin:c_dst_ymax, c_dst_xmin:c_dst_xmax] = conv_mask[src_ymin:src_ymax, src_xmin:src_xmax]

    metadata: dict[str, Any] = {
        "mask1_area_px": area1_px,
        "mask2_area_px": area2_px,
        "minkowski_area_px": minkowski_area_px,
        "width_px": minkowski_width,
        "height_px": minkowski_height,
        "canvas_width": out_w,
        "canvas_height": out_h,
        "origin_out": (out_x0, out_y0),
        "r_x_min": float(r_x_min),
        "r_x_max": float(r_x_max),
        "r_y_min": float(r_y_min),
        "r_y_max": float(r_y_max),
    }

    return out_mask, metadata


def save_mask_image(mask: np.ndarray, output_path: str | Path) -> None:
    """Save a boolean mask as an image (white foreground on black background).

    Args:
        mask: 2D boolean array.
        output_path: Destination file path.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    img_data = (mask.astype(np.uint8)) * 255
    img = Image.fromarray(img_data, mode="L")
    img.save(path)


def compute_minkowski_for_images(
    image1_path: str | Path,
    image2_path: str | Path,
    output_path: str | Path,
    threshold: float = 128.0,
    canvas_mode: str = "fit",
    canvas_size: tuple[int, int] | None = None,
    padding: int = 10,
    origin1: tuple[float, float] | None = None,
    origin2: tuple[float, float] | None = None,
    pixel_scale_mm: float = 1.0,
) -> dict[str, Any]:
    """Load two cross-section images, compute their Minkowski sum, and write the output image.

    Args:
        image1_path: Path to first input image.
        image2_path: Path to second input image.
        output_path: Path to write the Minkowski sum image.
        threshold: Pixel intensity threshold (0-255) for binarization.
        canvas_mode: Canvas mode ('fit', 'same', 'tight', 'custom').
        canvas_size: Explicit canvas size (width, height) if desired.
        padding: Padding in pixels around bounding box.
        origin1: Custom origin for image 1.
        origin2: Custom origin for image 2.
        pixel_scale_mm: Physical length per pixel in millimeters (default: 1.0 mm).

    Returns:
        Dictionary containing summary metrics and metadata.
    """
    mask1, default_orig1 = load_image_mask(image1_path, threshold=threshold)
    mask2, default_orig2 = load_image_mask(image2_path, threshold=threshold)

    orig1 = origin1 if origin1 is not None else default_orig1
    orig2 = origin2 if origin2 is not None else default_orig2

    out_mask, meta = minkowski_sum(
        mask1=mask1,
        mask2=mask2,
        origin1=orig1,
        origin2=orig2,
        canvas_mode=canvas_mode,
        canvas_size=canvas_size,
        padding=padding,
    )

    save_mask_image(out_mask, output_path)

    # Compute physical units
    scale = pixel_scale_mm
    area_px = meta["minkowski_area_px"]
    area_mm2 = area_px * (scale**2)
    area_cm2 = area_mm2 / 100.0
    area_m2 = area_mm2 / 1_000_000.0

    area1_px = meta["mask1_area_px"]
    area1_mm2 = area1_px * (scale**2)
    area1_cm2 = area1_mm2 / 100.0
    area1_m2 = area1_mm2 / 1_000_000.0

    area2_px = meta["mask2_area_px"]
    area2_mm2 = area2_px * (scale**2)
    area2_cm2 = area2_mm2 / 100.0
    area2_m2 = area2_mm2 / 1_000_000.0

    meta["image1_path"] = str(image1_path)
    meta["image2_path"] = str(image2_path)
    meta["output_path"] = str(output_path)
    meta["pixel_scale_mm"] = scale
    meta["mask1_area_mm2"] = area1_mm2
    meta["mask1_area_cm2"] = area1_cm2
    meta["mask1_area_m2"] = area1_m2
    meta["mask2_area_mm2"] = area2_mm2
    meta["mask2_area_cm2"] = area2_cm2
    meta["mask2_area_m2"] = area2_m2
    meta["minkowski_area_mm2"] = area_mm2
    meta["minkowski_area_cm2"] = area_cm2
    meta["minkowski_area_m2"] = area_m2
    meta["width_mm"] = meta["width_px"] * scale
    meta["height_mm"] = meta["height_px"] * scale

    return meta


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compute the Minkowski sum of two 2D cross-section silhouette images.",
    )
    parser.add_argument("image1", type=Path, help="Path to first cross-section image (e.g., hummingbird/0_0.png)")
    parser.add_argument("image2", type=Path, help="Path to second cross-section image (e.g., x10/0_0.png)")
    parser.add_argument("output", type=Path, help="Path to write the resulting Minkowski sum image")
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
        help="Canvas sizing mode: 'fit' (expand canvas centered at origin to avoid clipping), "
        "'same' (preserve input image canvas size), or 'tight' (crop to bounding box) (default: fit)",
    )
    parser.add_argument(
        "--canvas-size",
        type=int,
        nargs="+",
        default=None,
        help="Explicit output canvas size in pixels: 'WIDTH HEIGHT' or 'SIZE' (square)",
    )
    parser.add_argument(
        "-p",
        "--padding",
        type=int,
        default=10,
        help="Padding in pixels around bounding box in 'fit' or 'tight' mode (default: 10)",
    )
    parser.add_argument(
        "--scale",
        type=float,
        default=1.0,
        help="Physical length represented by each pixel in millimeters (default: 1.0 mm/pixel)",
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

    canvas_sz: tuple[int, int] | None = None
    if args.canvas_size:
        if len(args.canvas_size) == 1:
            canvas_sz = (args.canvas_size[0], args.canvas_size[0])
        elif len(args.canvas_size) == 2:
            canvas_sz = (args.canvas_size[0], args.canvas_size[1])
        else:
            raise ValueError("--canvas-size expects 1 or 2 integer arguments")

    meta = compute_minkowski_for_images(
        image1_path=args.image1,
        image2_path=args.image2,
        output_path=args.output,
        threshold=args.threshold,
        canvas_mode=args.canvas_mode,
        canvas_size=canvas_sz,
        padding=args.padding,
        pixel_scale_mm=args.scale,
    )

    if not args.quiet:
        print(f"Minkowski Sum Generated Successfully: {meta['output_path']}")
        print(
            f"  Input 1 ({meta['image1_path']}): {meta['mask1_area_px']} px "
            f"({meta['mask1_area_m2']:.6f} m² / {meta['mask1_area_cm2']:.2f} cm²)"
        )
        print(
            f"  Input 2 ({meta['image2_path']}): {meta['mask2_area_px']} px "
            f"({meta['mask2_area_m2']:.6f} m² / {meta['mask2_area_cm2']:.2f} cm²)"
        )
        print(
            f"  Minkowski Sum Area: {meta['minkowski_area_px']} px "
            f"({meta['minkowski_area_m2']:.6f} m² / {meta['minkowski_area_cm2']:.2f} cm²)"
        )
        print(f"  Dimensions: {meta['width_mm']:.1f} mm (W) x {meta['height_mm']:.1f} mm (H)")
        print(f"  Output Canvas Size: {meta['canvas_width']} x {meta['canvas_height']} px")


if __name__ == "__main__":
    main()
