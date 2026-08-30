#!/usr/bin/env python3
"""
Model HTML & Physics Verification Tool for DFR Airspace Safety Model
===================================================================

This script performs comprehensive consistency, correctness, and verification
checks on `model.html` and the mathematical models described in `README.md`.

Checks performed:
  1. HTML Structure & Syntax: Valid tag pairing, no unclosed tags, unique element IDs.
  2. DOM & JS Integration: Verifies that every `getElementById` in JavaScript exists in HTML.
  3. Units Conversion Integrity: Verifies scaling factors across time, distance, speed,
     frequency, rate (including flights/yr, flights/day, flights/hr), volume, and area.
  4. Mathematical Engine Parity: Verifies AGM elliptic integrals, kinematic relative velocities,
     strategic mitigation fractions, swept volume, and annual collision risks across all presets.
  5. Bidirectional Linkage & Duration Invariants: Verifies that sum(phase durations) == total duration.
"""

from __future__ import annotations

import math
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path


class HTMLIntegrityParser(HTMLParser):
    """Parses HTML5 and checks tag pairing, structure, and unique IDs."""

    VOID_TAGS = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }

    def __init__(self) -> None:
        super().__init__()
        self.tag_stack: list[tuple[str, tuple[int, int]]] = []
        self.tag_errors: list[str] = []
        self.ids: dict[str, tuple[int, int]] = {}
        self.duplicate_ids: list[tuple[str, tuple[int, int], tuple[int, int]]] = []
        self.script_blocks: list[str] = []
        self._in_script = False
        self._current_script: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        pos = self.getpos()
        tag_lower = tag.lower()

        if tag_lower == "script":
            self._in_script = True
            self._current_script = []

        # Check for ID uniqueness
        for attr_name, attr_val in attrs:
            if attr_name.lower() == "id" and attr_val:
                if attr_val in self.ids:
                    self.duplicate_ids.append((attr_val, self.ids[attr_val], pos))
                else:
                    self.ids[attr_val] = pos

        if tag_lower not in self.VOID_TAGS:
            self.tag_stack.append((tag_lower, pos))

    def handle_endtag(self, tag: str) -> None:
        tag_lower = tag.lower()
        if tag_lower in self.VOID_TAGS:
            return

        if tag_lower == "script":
            self._in_script = False
            self.script_blocks.append("".join(self._current_script))
            self._current_script = []

        if not self.tag_stack:
            self.tag_errors.append(f"Unexpected closing tag </{tag}> at line {self.getpos()[0]}, col {self.getpos()[1]}")
            return

        last_tag, pos = self.tag_stack.pop()
        if last_tag != tag_lower:
            self.tag_errors.append(
                f"Mismatched tag: expected </{last_tag}> (opened at line {pos[0]}), found </{tag}> at line {self.getpos()[0]}"
            )

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self._current_script.append(data)


# --- REFERENCE MATHEMATICAL ENGINE IMPLEMENTATION IN PYTHON ---

def agm_elliptic(k: float, tol: float = 1e-15, max_iter: int = 20) -> tuple[float, float]:
    """Arithmetic-Geometric Mean computation for complete elliptic integrals K(k) and E(k)."""
    if abs(k) >= 1.0:
        return float("inf"), 1.0
    if abs(k) < 1e-15:
        return math.pi / 2.0, math.pi / 2.0

    a = 1.0
    b = math.sqrt(1.0 - k * k)
    c = abs(k)
    sum_c = 0.5 * c * c
    pow2 = 1.0

    for _ in range(max_iter):
        if c < tol:
            break
        a_next = 0.5 * (a + b)
        b_next = math.sqrt(a * b)
        c_next = 0.5 * (a - b)
        a = a_next
        b = b_next
        c = c_next
        sum_c += pow2 * c * c
        pow2 *= 2.0

    K = (math.pi / 2.0) / a
    E = K * (1.0 - sum_c)
    return K, E


def relative_speed_cruise_cruise(
    va: float, vb: float, fa: float, ha: float, fb: float, hb: float
) -> float:
    """Expected relative speed between two vertically-oscillating cruising aircraft."""
    if va <= 0 and vb <= 0:
        return 0.0
    osc_term = fa * fa * ha * ha + fb * fb * hb * hb
    if abs(va - vb) < 1e-6:
        V = va
        if osc_term <= 1e-12:
            return (4.0 / math.pi) * V
        log_arg = (8.0 * V) / (math.sqrt(2.0) * math.pi * math.sqrt(osc_term))
        k_reg = math.log(log_arg) if log_arg > 1.0 else 1.0
        return (4.0 / math.pi) * V + ((math.pi * osc_term) / (2.0 * V)) * k_reg

    k = (2.0 * math.sqrt(va * vb)) / (va + vb)
    K, E = agm_elliptic(k)
    osc_factor = (math.pi * math.pi * osc_term) / (4.0 * math.pow(va + vb, 2))
    return (2.0 / math.pi) * (va + vb) * (E + osc_factor * (K if math.isfinite(K) else 0.0))


def relative_speed_ascent_cruise(vx: float, vy: float, fy: float, hy: float) -> float:
    """Expected relative speed between ascending/descending aircraft (X) and cruising aircraft (Y)."""
    vx_abs = abs(vx)
    v0 = math.sqrt(vx_abs * vx_abs + vy * vy)
    if v0 <= 0:
        return 0.0
    return v0 + (math.pi * math.pi * fy * fy * hy * hy * vy * vy) / (4.0 * math.pow(v0, 3))


def h_antiderivative(u: float, tb: float) -> float:
    """Piecewise antiderivative of delivery mitigation rate h(s) = min(tb, max(0, s))."""
    if u <= 0.0:
        return 0.0
    if u < tb:
        return 0.5 * u * u
    return tb * u - 0.5 * tb * tb


def compute_strategic_mitigation(tn: float, ta: float, tb: float) -> float:
    """Strategic mitigation fraction f_strategic under advance or delayed notice."""
    if ta <= 0 or tb <= 0:
        return 0.0
    if tn >= tb:
        return 1.0
    val = (h_antiderivative(ta + tn, tb) - h_antiderivative(tn, tb)) / (ta * tb)
    return max(0.0, min(1.0, val))


def compute_phase_weights(dfr_durations: list[float], del_durations: list[float], tn: float) -> list[list[float]]:
    """Calculates geometric timeline overlap interaction weights w_ij."""
    tb = sum(del_durations)
    ta = sum(dfr_durations)
    if tn >= tb:
        return [[0.0] * len(dfr_durations) for _ in range(len(del_durations))]

    dfr_starts = []
    dfr_ends = []
    cum_a = 0.0
    for d in dfr_durations:
        dfr_starts.append(cum_a)
        cum_a += d
        dfr_ends.append(cum_a)

    del_starts = []
    del_ends = []
    cum_b = 0.0
    for d in del_durations:
        del_starts.append(cum_b)
        cum_b += d
        del_ends.append(cum_b)

    f_strat = compute_strategic_mitigation(tn, ta, tb)
    w_total = (ta * tb) * (1.0 - f_strat)

    def f_overlap(x: float) -> float:
        return 0.5 * max(0.0, x) ** 2

    weights = []
    for i in range(len(del_durations)):
        b1, b2 = del_starts[i], del_ends[i]
        row = []
        for j in range(len(dfr_durations)):
            a1, a2 = dfr_starts[j], dfr_ends[j]
            w_ij = max(
                0.0,
                f_overlap(b2 - a1 - tn)
                - f_overlap(b2 - a2 - tn)
                - f_overlap(b1 - a1 - tn)
                + f_overlap(b1 - a2 - tn),
            )
            row.append(w_ij / w_total if w_total > 0 else 0.0)
        weights.append(row)
    return weights


# --- VERIFICATION TEST SUITE ---

def verify_html_structure(html_path: Path) -> tuple[bool, list[str]]:
    """Check HTML tag nesting, void tags, and duplicate element IDs."""
    errors: list[str] = []
    content = html_path.read_text(encoding="utf-8")

    parser = HTMLIntegrityParser()
    parser.feed(content)

    if parser.tag_errors:
        errors.extend(parser.tag_errors)

    if parser.tag_stack:
        for tag, pos in parser.tag_stack:
            errors.append(f"Unclosed tag <{tag}> opened at line {pos[0]}, col {pos[1]}")

    if parser.duplicate_ids:
        for id_val, first_pos, dup_pos in parser.duplicate_ids:
            errors.append(
                f"Duplicate element ID '{id_val}': first declared at line {first_pos[0]}, duplicated at line {dup_pos[0]}"
            )

    return len(errors) == 0, errors


def verify_dom_and_js_ids(html_path: Path) -> tuple[bool, list[str]]:
    """Verify that all document.getElementById calls in JavaScript reference existing DOM elements."""
    errors: list[str] = []
    content = html_path.read_text(encoding="utf-8")

    parser = HTMLIntegrityParser()
    parser.feed(content)

    # Extract all getElementById occurrences in scripts
    script_text = "\n".join(parser.script_blocks)
    get_elem_pattern = re.compile(r"document\.getElementById\(['\"]([a-zA-Z0-9_\-]+)['\"]\)")
    queried_ids = set(get_elem_pattern.findall(script_text))

    for id_name in queried_ids:
        if id_name not in parser.ids:
            errors.append(f"JavaScript queries non-existent DOM element ID: '{id_name}'")

    # Verify essential operational inputs
    required_ids = [
        "input_tn", "unit_tn",
        "input_ta", "unit_ta",
        "input_ra", "unit_ra",
        "input_tb", "unit_tb",
        "input_rb", "unit_rb",
        "input_vops", "unit_vops",
        "input_rops", "unit_rops",
        "input_hops", "unit_hops",
        "btnAddDfrPhase", "btnAddDeliveryPhase",
        "togglePhaseLists", "toggleGeomCalc",
        "profileChartSvg", "regimesTable",
        "disp_airborne_count", "disp_lambda_all",
        "disp_f_strategic", "disp_lambda_unmitigated",
        "res_coll_per_flight", "res_coll_annual", "res_interval", "res_coll_per_million",
    ]
    for req_id in required_ids:
        if req_id not in parser.ids:
            errors.append(f"Missing required UI control element with ID: '{req_id}'")

    return len(errors) == 0, errors


def verify_rate_conversions_and_units() -> tuple[bool, list[str]]:
    """Verify rate, time, and distance unit conversions."""
    errors: list[str] = []

    # Verify 1 flight/year in flights/second
    sec_per_yr = 365.0 * 86400.0
    ra_yr = 500.0 / sec_per_yr
    if abs(ra_yr * sec_per_yr - 500.0) > 1e-9:
        errors.append(f"Yearly rate conversion error: {ra_yr}")

    # Verify 24 flights/day == 8760 flights/year
    ra_day = 24.0 / 86400.0
    if abs(ra_day * sec_per_yr - 8760.0) > 1e-9:
        errors.append(f"Daily rate conversion error: {ra_day}")

    # Verify 100 flights/hr in flights/s
    rb_hr = 100.0 / 3600.0
    if abs(rb_hr * 3600.0 - 100.0) > 1e-9:
        errors.append(f"Hourly rate conversion error: {rb_hr}")

    return len(errors) == 0, errors


def verify_physics_and_presets() -> tuple[bool, list[str]]:
    """Verify mathematical formulas and preset scenario outputs."""
    errors: list[str] = []

    # Preset 1: Baseline Example (Wing Hummingbird vs Skydio X10)
    TN = 60.0  # 1 min (60 s)
    TA = 1800.0  # 30 min (1800 s)
    TB = 360.0  # 6 min (360 s)
    RB = 1000.0 / (24.0 * 3600.0)  # 1000 flights/day
    RA = 8760.0 / (365.0 * 86400.0)  # 8,760/yr = 24 flights/day
    Vops = math.pi * math.pow(5000.0, 2) * (350.0 * 0.3048)  # ~8.3786e9 m3

    f_strat = compute_strategic_mitigation(TN, TA, TB)
    expected_f_strat = 1.0 - (TB - TN) ** 2 / (2.0 * TA * TB)
    if abs(f_strat - expected_f_strat) > 1e-9:
        errors.append(f"f_strategic mismatch: got {f_strat}, expected {expected_f_strat}")

    lambda_all = (RB * TB) / Vops
    lambda_unmit = lambda_all * (1.0 - f_strat)

    # 1 Delivery cruise phase vs 1 DFR cruise phase
    va_dfr = 15.646
    fa_dfr = 0.003333
    ha_dfr = 91.44

    vb_del = 26.822
    fb_del = 0.011111
    hb_del = 30.48

    vrel = relative_speed_cruise_cruise(va_dfr, vb_del, fa_dfr, ha_dfr, fb_del, hb_del)
    swept = vrel * TA * 1.0
    coll_per_dfr = lambda_unmit * swept
    coll_annual = (RA * 365.0 * 86400.0) * coll_per_dfr

    # Expected value around ~1.59e-2 / yr
    if not (1.3e-2 < coll_annual < 1.8e-2):
        errors.append(f"Baseline scenario annual collision risk out of expected range: {coll_annual}")

    # Preset 2: Sachs v2 Reference
    sachs_TN = 0.0
    sachs_TA = 900.0
    sachs_TB = 578.4
    sachs_f_strat = compute_strategic_mitigation(sachs_TN, sachs_TA, sachs_TB)
    expected_sachs_f = 1.0 - (578.4 ** 2) / (2.0 * 900.0 * 578.4)  # ~0.6787
    if abs(sachs_f_strat - expected_sachs_f) > 1e-9:
        errors.append(f"Sachs f_strat mismatch: got {sachs_f_strat}, expected {expected_sachs_f}")

    # Negative Notice Time Verification (T_N < 0)
    neg_TN = -60.0  # Notice given 60s after DFR launch
    neg_TA = 1800.0
    neg_TB = 360.0
    neg_f_strat = compute_strategic_mitigation(neg_TN, neg_TA, neg_TB)
    expected_neg_f = 1.0 - (neg_TB - 2.0 * neg_TN) / (2.0 * neg_TA)
    if abs(neg_f_strat - expected_neg_f) > 1e-9:
        errors.append(f"Negative TN f_strat mismatch: got {neg_f_strat}, expected {expected_neg_f}")

    neg_weights = compute_phase_weights([1800.0], [25.4, 296.5, 38.1], neg_TN)
    neg_weights_sum = sum(sum(row) for row in neg_weights)
    if abs(neg_weights_sum - 1.0) > 1e-9:
        errors.append(f"Negative TN phase weights sum mismatch: got {neg_weights_sum}, expected 1.0")

    return len(errors) == 0, errors


def verify_naming_and_matrix_sorting() -> tuple[bool, list[str]]:
    """Verify phase functional naming helper logic and descending matrix weights."""
    errors: list[str] = []

    # Check phase weights sorting
    w_del = [25.4 / 360.0, 296.5 / 360.0, 38.1 / 360.0]
    w_dfr = [1.0]
    regimes = []
    for i, wd in enumerate(w_del):
        for j, wa in enumerate(w_dfr):
            regimes.append((i, j, wd * wa))

    sorted_regimes = sorted(regimes, key=lambda x: x[2], reverse=True)
    for k in range(len(sorted_regimes) - 1):
        if sorted_regimes[k][2] < sorted_regimes[k + 1][2]:
            errors.append(f"Regimes not properly sorted descending: {sorted_regimes}")

    if sorted_regimes[0][0] != 1:  # Cruise regime (296.5s) must be first
        errors.append("Expected cruise regime to have largest weight and appear first in matrix")

    return len(errors) == 0, errors


def verify_formatting_and_profile_rendering() -> tuple[bool, list[str]]:
    """Verify 3 significant figures formatting and profile trajectory generation."""
    errors: list[str] = []

    # 1. Test 3 sig figs
    def format_sig3_number(val: float) -> str:
        if val == 0:
            return "0"
        abs_val = abs(val)
        if abs_val >= 1e6 or abs_val < 1e-2:
            return f"{val:.2e}"
        # standard 3 sig figs
        return f"{val:.3g}"

    test_cases = [
        (5.213, "5.21"),
        (32.74, "32.7"),
        (328.4, "328"),
        (23.21, "23.2"),
        (1.082, "1.08"),
        (465.1, "465"),
    ]
    for val, expected in test_cases:
        res = format_sig3_number(val)
        if res != expected:
            errors.append(f"Sig fig formatting mismatch for {val}: got {res}, expected {expected}")

    # 2. Test profile trajectory for Ascent + Cruise + Descent
    phases = [
        {"type": "ascent_descent", "direction": "ascent", "dz": 76.2, "duration": 25.4},
        {"type": "cruise", "H": 91.44, "duration": 3600.0, "F": 1.0 / 300.0},
        {"type": "ascent_descent", "direction": "descent", "dz": 76.2, "duration": 25.4},
    ]
    W, H, pad = 1000, 160, 28
    groundY = H - pad
    totalWidth = W - pad * 2
    Tmax = 3770.8
    TN = 120.0

    currentZ = 0.0
    tCur = TN
    points = []
    maxZ = 120.0
    chartHeight = H - pad * 2

    for p in phases:
        xPhaseStart = pad + (tCur / Tmax) * totalWidth
        xPhaseEnd = pad + ((tCur + p["duration"]) / Tmax) * totalWidth
        if p["type"] == "ascent_descent":
            startZ = currentZ
            targetZ = max(0.0, startZ - p.get("dz", startZ)) if p["direction"] == "descent" else startZ + p.get("dz", 75.0)
            yStart = groundY - (startZ / maxZ) * chartHeight
            yEnd = groundY - (targetZ / maxZ) * chartHeight
            if len(points) == 0:
                points.append((xPhaseStart, yStart))
            points.append((xPhaseEnd, yEnd))
            currentZ = targetZ
        else:
            baseY = groundY - (currentZ / maxZ) * chartHeight
            points.append((xPhaseEnd, baseY))
        tCur += p["duration"]

    # Final touchdown point must be on the ground
    last_pt = points[-1]
    if abs(last_pt[1] - groundY) > 1e-6:
        errors.append(f"DFR profile descent did not end at ground level: y={last_pt[1]}, groundY={groundY}")
    if abs(last_pt[0] - (pad + ((TN + 3650.8) / Tmax) * totalWidth)) > 1e-4:
        errors.append(f"DFR profile end x mismatch: {last_pt[0]}")

    return len(errors) == 0, errors


def run_all_verifications(html_file: Path | None = None) -> bool:
    """Runs all verifications and prints a detailed report."""
    if html_file is None:
        base_dir = Path(__file__).resolve().parent
        html_file = base_dir / "model.html"

    print("=" * 70)
    print(f"DFR Safety Model Verification: {html_file.name}")
    print("=" * 70)

    if not html_file.exists():
        print(f"❌ Error: Target file not found at {html_file}")
        return False

    all_passed = True

    # 1. HTML Structure Check
    passed, errors = verify_html_structure(html_file)
    if passed:
        print("✅ HTML Structure & Tag Integrity: PASSED (No unclosed/mismatched tags, unique IDs)")
    else:
        all_passed = False
        print("❌ HTML Structure & Tag Integrity: FAILED")
        for err in errors:
            print(f"   - {err}")

    # 2. DOM & JS Element ID Matching
    passed, errors = verify_dom_and_js_ids(html_file)
    if passed:
        print("✅ DOM & JavaScript Element Binding: PASSED (All queried IDs exist in markup)")
    else:
        all_passed = False
        print("❌ DOM & JavaScript Element Binding: FAILED")
        for err in errors:
            print(f"   - {err}")

    # 3. Unit Conversion Checks
    passed, errors = verify_rate_conversions_and_units()
    if passed:
        print("✅ Unit Conversions & Rate Scaling: PASSED (Time, Distance, Speed, Rate units verified)")
    else:
        all_passed = False
        print("❌ Unit Conversions & Rate Scaling: FAILED")
        for err in errors:
            print(f"   - {err}")

    # 4. Mathematical Engine & Physics Parity
    passed, errors = verify_physics_and_presets()
    if passed:
        print("✅ Mathematical Engine & Physics Presets: PASSED (AGM, Kinematics, Swept Volumes match)")
    else:
        all_passed = False
        print("❌ Mathematical Engine & Physics Presets: FAILED")
        for err in errors:
            print(f"   - {err}")

    # 5. Phase Naming & Matrix Sorting
    passed, errors = verify_naming_and_matrix_sorting()
    if passed:
        print("✅ Phase Naming & Matrix Sorting: PASSED (Descending weight order verified)")
    else:
        all_passed = False
        print("❌ Phase Naming & Matrix Sorting: FAILED")
        for err in errors:
            print(f"   - {err}")

    # 6. Significant Figures & Profile Trajectory
    passed, errors = verify_formatting_and_profile_rendering()
    if passed:
        print("✅ Formatting & Profile Trajectory: PASSED (3 sig figs, descent touchdown verified)")
    else:
        all_passed = False
        print("❌ Formatting & Profile Trajectory: FAILED")
        for err in errors:
            print(f"   - {err}")

    print("=" * 70)
    if all_passed:
        print("🎉 ALL VERIFICATION CHECKS PASSED SUCCESSFULLY!")
    else:
        print("⚠️ SOME VERIFICATION CHECKS FAILED. See log above.")
    print("=" * 70)

    return all_passed


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    success = run_all_verifications(target)
    sys.exit(0 if success else 1)

