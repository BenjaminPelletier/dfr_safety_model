from pathlib import Path
import pytest
from verify_model import (
    compute_phase_weights,
    compute_strategic_mitigation,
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


def test_negative_notice_time():
    """Verify mitigation fraction and phase weights with negative notice times."""
    ta = 1800.0
    tb = 360.0
    tn = -60.0  # Notice given 60s after DFR launch

    # When TA + TN >= TB: f_strategic = 1 - (TB - 2*TN) / (2*TA) = 1 - (360 - 2*(-60)) / (2 * 1800) = 1 - 480 / 3600 = 13/15
    f_strat = compute_strategic_mitigation(tn, ta, tb)
    assert abs(f_strat - (1.0 - 480.0 / 3600.0)) < 1e-9

    # Verify weights sum to 1
    dfr_phases = [30.0, 1770.0]  # First phase occurs entirely before notice at 60s
    del_phases = [25.4, 296.5, 38.1]
    weights = compute_phase_weights(dfr_phases, del_phases, tn)
    total_w = sum(sum(row) for row in weights)
    assert abs(total_w - 1.0) < 1e-9

    # For the first DFR phase [0, 30], since 30 <= -TN = 60, all delivery phases
    # are encountered proportionally to their full mission durations
    w_del_in_first_dfr = [weights[i][0] for i in range(len(del_phases))]
    sum_first_dfr = sum(w_del_in_first_dfr)
    assert sum_first_dfr > 0
    del_proportions = [w / sum_first_dfr for w in w_del_in_first_dfr]
    expected_proportions = [d / tb for d in del_phases]
    for p, exp in zip(del_proportions, expected_proportions):
        assert abs(p - exp) < 1e-9

    # Sachs v2 case: TA = 900s (15 min), TB = 578.4s (9.64 min)
    sachs_ta = 900.0
    sachs_tb = 578.4
    # TN = -11 min (-660s): notice at 11 min, leaving 4 min of clearing before DFR end
    # Partial clearance: (TA + TN)^2 / (2 * TA * TB) = (240)^2 / (2 * 900 * 578.4) = ~5.53%
    f_sachs_neg11 = compute_strategic_mitigation(-660.0, sachs_ta, sachs_tb)
    expected_sachs_neg11 = (240.0 ** 2) / (2.0 * sachs_ta * sachs_tb)
    assert abs(f_sachs_neg11 - expected_sachs_neg11) < 1e-9
    assert 0.055 < f_sachs_neg11 < 0.056

    # TN = -15 min (-900s): notice given at end of DFR flight -> 0% mitigation
    f_sachs_neg15 = compute_strategic_mitigation(-900.0, sachs_ta, sachs_tb)
    assert abs(f_sachs_neg15 - 0.0) < 1e-9


def test_run_all_verifications(html_path):
    assert run_all_verifications(html_path)
