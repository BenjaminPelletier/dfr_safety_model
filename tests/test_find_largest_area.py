from pathlib import Path
import tempfile

import numpy as np
from PIL import Image
import pytest

from cross_sections.find_largest_area import (
    find_largest_area,
    load_folder_images,
)


def test_load_folder_images_real():
    """Test loading images from the real hummingbird cross-section folder."""
    hb_dir = Path(__file__).parent.parent / "cross_sections" / "hummingbird"
    assert hb_dir.exists()

    entries = load_folder_images(hb_dir)
    assert len(entries) == 144
    assert all(e.area_px > 0 for e in entries)
    assert all(e.crop.size > 0 for e in entries)


def test_load_folder_errors():
    """Test error handling for non-existent and empty directories."""
    with pytest.raises(FileNotFoundError):
        load_folder_images("non_existent_folder_xyz_123")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Directory with no images
        with pytest.raises(ValueError, match="No supported image files"):
            load_folder_images(tmpdir)

        # File instead of directory
        fake_file = Path(tmpdir) / "test.txt"
        fake_file.write_text("hello")
        with pytest.raises(NotADirectoryError):
            load_folder_images(fake_file)


def test_find_largest_area_synthetic():
    """Verify finding the largest pair in synthetic folder with known shapes."""
    with tempfile.TemporaryDirectory() as tmpdir1, tempfile.TemporaryDirectory() as tmpdir2:
        dir1 = Path(tmpdir1)
        dir2 = Path(tmpdir2)

        # In dir1: small (10x10) and large (40x40)
        img_small = np.zeros((100, 100), dtype=np.uint8)
        img_small[45:55, 45:55] = 255
        Image.fromarray(img_small).save(dir1 / "small.png")

        img_large = np.zeros((100, 100), dtype=np.uint8)
        img_large[30:70, 30:70] = 255
        Image.fromarray(img_large).save(dir1 / "large.png")

        # In dir2: medium (20x20) and big (50x50)
        img_med = np.zeros((100, 100), dtype=np.uint8)
        img_med[40:60, 40:60] = 255
        Image.fromarray(img_med).save(dir2 / "medium.png")

        img_big = np.zeros((100, 100), dtype=np.uint8)
        img_big[25:75, 25:75] = 255
        Image.fromarray(img_big).save(dir2 / "big.png")

        out_img_path = Path(tmpdir1) / "max_sum.png"
        res = find_largest_area(
            folder1=dir1,
            folder2=dir2,
            output_path=out_img_path,
        )

        assert res["target"] == "max"
        assert res["image1_filename"] == "large.png"
        assert res["image2_filename"] == "big.png"
        # Large (40x40) + Big (50x50) -> (40+50-1) * (40+50-1) = 89 * 89 = 7921
        assert res["best_minkowski_area_px"] == 89 * 89
        assert out_img_path.exists()


def test_find_minimum_area_synthetic():
    """Verify finding the minimum pair in synthetic folder with known shapes."""
    with tempfile.TemporaryDirectory() as tmpdir1, tempfile.TemporaryDirectory() as tmpdir2:
        dir1 = Path(tmpdir1)
        dir2 = Path(tmpdir2)

        # In dir1: small (10x10) and large (40x40)
        img_small = np.zeros((100, 100), dtype=np.uint8)
        img_small[45:55, 45:55] = 255
        Image.fromarray(img_small).save(dir1 / "small.png")

        img_large = np.zeros((100, 100), dtype=np.uint8)
        img_large[30:70, 30:70] = 255
        Image.fromarray(img_large).save(dir1 / "large.png")

        # In dir2: medium (20x20) and big (50x50)
        img_med = np.zeros((100, 100), dtype=np.uint8)
        img_med[40:60, 40:60] = 255
        Image.fromarray(img_med).save(dir2 / "medium.png")

        img_big = np.zeros((100, 100), dtype=np.uint8)
        img_big[25:75, 25:75] = 255
        Image.fromarray(img_big).save(dir2 / "big.png")

        res = find_largest_area(
            folder1=dir1,
            folder2=dir2,
            find_min=True,
        )

        assert res["target"] == "min"
        assert res["image1_filename"] == "small.png"
        assert res["image2_filename"] == "medium.png"
        # Small (10x10) + Medium (20x20) -> (10+20-1) * (10+20-1) = 29 * 29 = 841
        assert res["best_minkowski_area_px"] == 29 * 29


def test_find_largest_area_same_folder():
    """Verify same-folder search evaluates n(n+1)/2 pairs and finds symmetric max."""
    with tempfile.TemporaryDirectory() as tmpdir:
        folder = Path(tmpdir)

        # 3 shapes: small (10x10), medium (20x20), large (30x30)
        for name, sz in [("a.png", 10), ("b.png", 20), ("c.png", 30)]:
            img = np.zeros((100, 100), dtype=np.uint8)
            img[50 - sz // 2 : 50 + sz // 2, 50 - sz // 2 : 50 + sz // 2] = 255
            Image.fromarray(img).save(folder / name)

        res = find_largest_area(folder1=folder, folder2=folder)

        # 3 images -> 3 * 4 / 2 = 6 pairs
        assert res["total_pairs"] == 6
        assert res["image1_filename"] == "c.png"
        assert res["image2_filename"] == "c.png"
        # 30 + 30 - 1 = 59 -> 59 * 59 = 3481
        assert res["best_minkowski_area_px"] == 59 * 59


def test_find_largest_area_real():
    """Test find_largest_area (max) on actual hummingbird and x10 cross sections."""
    hb_dir = Path(__file__).parent.parent / "cross_sections" / "hummingbird"
    x10_dir = Path(__file__).parent.parent / "cross_sections" / "x10"

    res = find_largest_area(
        folder1=hb_dir,
        folder2=x10_dir,
    )

    assert res["total_pairs"] == 144 * 144
    assert res["image1_filename"] == "30_85.png"
    assert res["image2_filename"] == "135_85.png"
    assert res["best_minkowski_area_px"] == 3262654
    assert res["best_minkowski_area_m2"] > 3.26


def test_find_minimum_area_real():
    """Test find_largest_area with find_min=True on actual hummingbird and x10 cross sections."""
    hb_dir = Path(__file__).parent.parent / "cross_sections" / "hummingbird"
    x10_dir = Path(__file__).parent.parent / "cross_sections" / "x10"

    res = find_largest_area(
        folder1=hb_dir,
        folder2=x10_dir,
        find_min=True,
    )

    assert res["total_pairs"] == 144 * 144
    assert res["image1_filename"] == "90_0.png"
    assert res["image2_filename"] == "0_0.png"
    assert res["best_minkowski_area_px"] == 734636
    assert res["best_minkowski_area_m2"] < 0.74
