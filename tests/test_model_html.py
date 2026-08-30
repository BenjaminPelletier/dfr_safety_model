from pathlib import Path
import pytest
from verify_model import (
    verify_html_structure,
    verify_dom_and_js_ids,
    verify_rate_conversions_and_units,
    verify_physics_and_presets,
    verify_naming_and_matrix_sorting,
    verify_formatting_and_profile_rendering,
    run_all_verifications,
)


@pytest.fixture
def html_path():
    base = Path(__file__).resolve().parent.parent
    return base / "model.html"


def test_html_structure(html_path):
    passed, errors = verify_html_structure(html_path)
    assert passed, f"HTML structure errors: {errors}"


def test_dom_and_js_ids(html_path):
    passed, errors = verify_dom_and_js_ids(html_path)
    assert passed, f"DOM/JS ID errors: {errors}"


def test_rate_conversions_and_units():
    passed, errors = verify_rate_conversions_and_units()
    assert passed, f"Units/rate errors: {errors}"


def test_physics_and_presets():
    passed, errors = verify_physics_and_presets()
    assert passed, f"Physics/preset errors: {errors}"


def test_naming_and_matrix_sorting():
    passed, errors = verify_naming_and_matrix_sorting()
    assert passed, f"Naming/sorting errors: {errors}"


def test_formatting_and_profile_rendering():
    passed, errors = verify_formatting_and_profile_rendering()
    assert passed, f"Formatting/profile errors: {errors}"


def test_run_all_verifications(html_path):
    assert run_all_verifications(html_path)
