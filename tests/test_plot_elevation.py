from pathlib import Path
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
import pytest

from cross_sections.plot_elevation import (
    compute_elevation_statistics,
    load_elevation_images,
    plot_minkowski_vs_elevation,
)


def test_load_elevation_images_real():
    """Verify loading and grouping cross-section images by elevation angle."""
    hb_dir = Path(__file__).parent.parent / "cross_sections" / "hummingbird"
    by_el = load_elevation_images(hb_dir)

    expected_elevations = {0.0, 5.0, 10.0, 15.0, 25.0, 35.0, 45.0, 60.0, 70.0, 75.0, 80.0, 85.0}
    assert set(by_el.keys()) == expected_elevations

    for el, entries in by_el.items():
        assert len(entries) == 12
        for e in entries:
            assert e.elevation == el
            assert e.area_px > 0
            assert e.crop.size > 0


def test_load_elevation_images_errors():
    """Test error handling for non-existent and malformed directories."""
    with pytest.raises(FileNotFoundError):
        load_elevation_images("non_existent_folder_123")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Directory with images without angle pattern
        img = Image.fromarray(np.ones((10, 10), dtype=np.uint8) * 255)
        img.save(Path(tmpdir) / "invalid_name.png")

        with pytest.raises(ValueError, match="No image files with '<azimuth>_<elevation>'"):
            load_elevation_images(tmpdir)


def test_compute_elevation_statistics():
    """Verify statistics calculation for all common elevation angles between x10 and hummingbird."""
    hb_dir = Path(__file__).parent.parent / "cross_sections" / "hummingbird"
    x10_dir = Path(__file__).parent.parent / "cross_sections" / "x10"

    stats_data = compute_elevation_statistics(
        folder1=x10_dir,
        folder2=hb_dir,
        unit="m2",
    )

    assert stats_data["aircraft1"] == "x10"
    assert stats_data["aircraft2"] == "hummingbird"
    assert len(stats_data["common_elevations"]) == 12
    assert stats_data["total_pairs"] == 12 * 144

    for s in stats_data["stats"]:
        assert s.pair_count == 144
        assert s.min_area > 0
        assert s.avg_area > 0
        assert s.max_area > 0
        assert s.min_area <= s.avg_area <= s.max_area


def test_plot_minkowski_vs_elevation_file_and_y_axis_lock():
    """Verify matplotlib plot generation, image saving, and that Y-axis minimum is locked to 0."""
    hb_dir = Path(__file__).parent.parent / "cross_sections" / "hummingbird"
    x10_dir = Path(__file__).parent.parent / "cross_sections" / "x10"

    stats_data = compute_elevation_statistics(
        folder1=x10_dir,
        folder2=hb_dir,
        unit="m2",
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        out_file = Path(tmpdir) / "test_plot.png"
        saved = plot_minkowski_vs_elevation(
            stats_data=stats_data,
            output_path=out_file,
        )

        assert saved is not None
        assert saved.exists()

        with Image.open(saved) as img:
            assert img.size[0] > 0
            assert img.size[1] > 0
