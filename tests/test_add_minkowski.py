import tempfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from cross_sections.add_minkowski import (
    compute_minkowski_for_images,
    load_image_mask,
    minkowski_sum,
    save_mask_image,
)


def test_minkowski_rectangles():
    """Verify Minkowski sum of two rectangles has exact expected dimensions and area."""
    # Rectangle A: 10 x 20
    mask1 = np.zeros((50, 50), dtype=bool)
    mask1[20:30, 15:35] = True  # height 10, width 20

    # Rectangle B: 6 x 8
    mask2 = np.zeros((50, 50), dtype=bool)
    mask2[22:28, 21:29] = True  # height 6, width 8

    out_mask, meta = minkowski_sum(mask1, mask2, canvas_mode="tight", padding=0)

    expected_height = 10 + 6 - 1  # 15
    expected_width = 20 + 8 - 1  # 27
    expected_area = expected_height * expected_width  # 405

    assert meta["height_px"] == expected_height
    assert meta["width_px"] == expected_width
    assert meta["minkowski_area_px"] == expected_area
    assert out_mask.shape == (expected_height, expected_width)
    assert np.all(out_mask)  # Solid rectangle


def test_minkowski_commutativity():
    """Verify that A ⊕ B == B ⊕ A."""
    # Create arbitrary non-convex shape A (e.g. L-shape)
    mask1 = np.zeros((60, 60), dtype=bool)
    mask1[10:40, 10:20] = True
    mask1[30:40, 10:40] = True

    # Create arbitrary shape B (e.g. circle / disk)
    mask2 = np.zeros((60, 60), dtype=bool)
    yy, xx = np.ogrid[:60, :60]
    mask2[(yy - 30) ** 2 + (xx - 30) ** 2 <= 10**2] = True

    _, meta1 = minkowski_sum(mask1, mask2, canvas_mode="tight", padding=5)
    _, meta2 = minkowski_sum(mask2, mask1, canvas_mode="tight", padding=5)

    assert meta1["minkowski_area_px"] == meta2["minkowski_area_px"]
    assert meta1["width_px"] == meta2["width_px"]
    assert meta1["height_px"] == meta2["height_px"]


def test_minkowski_identity():
    """Verify that Minkowski sum with a single point at the origin returns the original shape."""
    mask1 = np.zeros((50, 50), dtype=bool)
    mask1[15:35, 20:40] = True

    # Single pixel at origin (25, 25) for 50x50 centered
    mask_point = np.zeros((50, 50), dtype=bool)
    mask_point[25, 25] = True

    origin = (25.0, 25.0)
    out_mask, meta = minkowski_sum(
        mask1,
        mask_point,
        origin1=origin,
        origin2=origin,
        canvas_mode="same",
    )

    assert meta["minkowski_area_px"] == int(mask1.sum())
    assert np.array_equal(out_mask, mask1)


def test_minkowski_empty():
    """Verify handling when one or both inputs are empty."""
    mask_empty = np.zeros((50, 50), dtype=bool)
    mask_full = np.ones((50, 50), dtype=bool)

    out_mask, meta = minkowski_sum(mask_empty, mask_full)
    assert meta["minkowski_area_px"] == 0
    assert not np.any(out_mask)


def test_canvas_modes():
    """Test 'fit', 'same', 'tight', and custom canvas modes."""
    mask1 = np.zeros((100, 100), dtype=bool)
    mask1[40:60, 40:60] = True
    mask2 = np.zeros((100, 100), dtype=bool)
    mask2[45:55, 45:55] = True

    # Tight
    out_tight, meta_tight = minkowski_sum(mask1, mask2, canvas_mode="tight", padding=4)
    expected_h = (20 + 10 - 1) + 8
    expected_w = (20 + 10 - 1) + 8
    assert out_tight.shape == (expected_h, expected_w)

    # Same
    out_same, meta_same = minkowski_sum(mask1, mask2, canvas_mode="same")
    assert out_same.shape == (100, 100)

    # Fit
    out_fit, meta_fit = minkowski_sum(mask1, mask2, canvas_mode="fit", padding=10)
    assert out_fit.shape[0] >= meta_tight["height_px"]
    assert out_fit.shape[1] >= meta_tight["width_px"]

    # Custom
    out_custom, _ = minkowski_sum(mask1, mask2, canvas_size=(150, 120))
    assert out_custom.shape == (120, 150)


def test_real_cross_sections():
    """Test with actual hummingbird and x10 cross-section images."""
    hb_path = Path(__file__).parent.parent / "cross_sections" / "hummingbird" / "0_0.png"
    x10_path = Path(__file__).parent.parent / "cross_sections" / "x10" / "0_0.png"

    assert hb_path.exists(), f"Missing {hb_path}"
    assert x10_path.exists(), f"Missing {x10_path}"

    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = Path(tmpdir) / "minkowski_hb_x10_0_0.png"

        meta = compute_minkowski_for_images(
            image1_path=hb_path,
            image2_path=x10_path,
            output_path=out_path,
            threshold=128.0,
            canvas_mode="fit",
        )

        assert out_path.exists()
        assert meta["mask1_area_px"] > 0
        assert meta["mask1_area_m2"] > 0
        assert meta["mask1_area_cm2"] > 0
        assert meta["mask2_area_px"] > 0
        assert meta["mask2_area_m2"] > 0
        assert meta["mask2_area_cm2"] > 0
        assert meta["minkowski_area_px"] > 0
        assert meta["minkowski_area_m2"] > 0
        assert meta["width_mm"] > 0
        assert meta["height_mm"] > 0

        # Load saved image and verify
        saved_img = Image.open(out_path)
        assert saved_img.mode == "L"
        arr = np.array(saved_img)
        assert arr.max() == 255
        assert np.sum(arr == 255) == meta["minkowski_area_px"]


def test_save_mask_image():
    """Test saving a mask directly using save_mask_image."""
    mask = np.array([[True, False], [False, True]], dtype=bool)
    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = Path(tmpdir) / "test_save.png"
        save_mask_image(mask, out_path)
        assert out_path.exists()
        loaded = Image.open(out_path)
        arr = np.array(loaded)
        assert arr.shape == (2, 2)
        assert arr[0, 0] == 255
        assert arr[0, 1] == 0


def test_file_not_found():
    """Verify FileNotFoundError is raised for non-existent image."""
    with pytest.raises(FileNotFoundError):
        load_image_mask("non_existent_image_12345.png")
