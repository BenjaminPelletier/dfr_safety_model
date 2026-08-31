# AI Agent Collaboration Guide — DFR Safety Model (EBSM)

This document provides essential architectural context, mathematical models, testing workflows, and cross-model comparison insights for AI agents and developers working in `utmimplementationus/airspace_risk/dfr_safety_model/`.

---

## 1. Directory Structure & Key Files

```
dfr_safety_model/
├── model.html              # Standalone interactive single-page web tool (vanilla JS/CSS/SVG)
├── README.md               # High-level specification, operational concepts, and formula summaries
├── derivations.md          # Complete mathematical derivations for all core mechanics
├── verify_model.py         # Automated verification suite (HTML integrity, DOM bindings, math parity)
├── pyproject.toml          # Python project configuration (pytest, ruff, dependencies)
├── tests/                  # Automated unit tests for cross-sections, plotting, and model physics
│   ├── test_model_html.py  # Tests model.html mathematical parity and structure against Python
│   ├── test_add_minkowski.py
│   ├── test_find_largest_area.py
│   └── test_plot_elevation.py
├── cross_sections/         # 2D silhouette projections, Minkowski sum convolution scripts
│   ├── add_minkowski.py    # Generates Minkowski sums of aircraft silhouettes
│   ├── find_largest_area.py# Identifies worst-case cross-sectional area across angles
│   ├── plot_elevation.py   # Plots cross-sectional area vs. relative elevation angle
│   ├── hummingbird/        # Silhouette PNGs for Wing Hummingbird
│   └── x10/                # Silhouette PNGs for Skydio X10
├── ai_discussion_notes/    # Historical design rationale and AI working notes
└── assets/                 # Generated figures and diagrams embedded in README.md
```

---

## 2. Core Model Architecture & Mechanics

The **Enhanced Bird Strike Model (EBSM)** generalizes the Vaira / AFIT spatial Poisson collision model ($\mathbb{E}[N] = \lambda V_{\text{swept}}$) to pairwise drone encounters between high-volume delivery operations (Operator B) and Drone-as-a-First-Responder (DFR) operations (Operator A):

$$\mathbb{E}[N_{\text{collisions,annual}}] = R_{A,\text{annual}} \cdot \lambda_{\text{unmitigated}} \cdot \sum_{i,j} w_{ij} D_{\text{rel},ij} A_{x,ij}$$

### A. Relative Kinematics ($D_{\text{rel}}$ & $\mathbb{E}[v_{\text{rel}}]$)
- Relative velocity between moving aircraft is integrated across unconstrained 2D headings using complete elliptic integrals computed via the **Arithmetic-Geometric Mean (AGM)**:
  $$\mathbb{E}[v_{\text{rel}}] \approx \frac{2}{\pi} (V_A + V_B) \left[ E(k) + \frac{\pi^2 \left(F_A^2 H_A^2 + F_B^2 H_B^2\right)}{4 (V_A + V_B)^2} K(k) \right], \quad k = \frac{2\sqrt{V_A V_B}}{V_A + V_B}$$
- For equal horizontal speeds ($V_A = V_B$), $k = 1$; the logarithmic singularity in $K(k)$ is regularized using the vertical oscillation scale $\sqrt{F_A^2 H_A^2 + F_B^2 H_B^2}$.
- Specialized formulas apply when one or both aircraft are ascending/descending in place (see [derivations.md](derivations.md#hover-climbdescent--cruise)).

### B. Strategic Deconfliction Preemption & Negative Notice ($T_N$, $f_{\text{strategic}}$)
- Under ASTM F3548 rules, when DFR launches with notice $T_N$, delivery flights not yet airborne are preempted pre-takeoff (Scenario 1).
- The strategic mitigation fraction $f_{\text{strategic}}$ is evaluated via the piecewise antiderivative $H(u, T_B) = \int_0^u \min(T_B, \max(0, s)) \, ds$:
  $$f_{\text{strategic}} = \frac{H(T_A + T_N, T_B) - H(T_N, T_B)}{T_A T_B}$$
  - **Advance Notice ($T_N \ge T_B$):** $f_{\text{strategic}} = 1.0$ (100% mitigated, 0 collisions).
  - **Notice at Launch ($T_N = 0$):** $f_{\text{strategic}} = 1 - \frac{T_B}{2 T_A}$ ($67.87\%$ mitigated for $T_A=15\text{m}, T_B=9.64\text{m}$).
  - **Delayed / Negative Notice ($T_N \le -T_A$):** $f_{\text{strategic}} = 0.0$ ($100\%$ unmitigated / continuous operations).

### C. Multi-Phase Timeline Overlap ($W_{ij}$ & $w_{ij}$)
- Missions are partitioned into sequential delivery phases $i$ and DFR phases $j$.
- Unmitigated overlap weight $W_{ij}$ (units of $\text{s}^2$) is the area of active encounter overlap in the $(t, \tau_B)$ plane where $\tau_B - t \ge T_N$:
  $$W_{ij} = F(t_{B,i}^{\text{end}} - t_{A,j}^{\text{start}} - T_N) - F(t_{B,i}^{\text{end}} - t_{A,j}^{\text{end}} - T_N) - F(t_{B,i}^{\text{start}} - t_{A,j}^{\text{start}} - T_N) + F(t_{B,i}^{\text{start}} - t_{A,j}^{\text{end}} - T_N)$$
  where $F(x) = \frac{1}{2}\max(0, x)^2$. Normalized weights $w_{ij} = W_{ij} / \sum W_{ij}$ sum to $1.0$.

### D. Out-and-Back Operational Density & Effective Volume ($V_{\text{ops}}$)
- In addition to the simple cylinder model ($V_{\text{ops}} = \pi R_{\text{ops}}^2 H_{\text{ops}}$), [model.html](model.html) includes an **Out-and-Back Operations Calculator**.
- It evaluates the radial density gradient $\rho(r) \propto 1/r$ from a central hub and dwell time fractions at delivery ($t_{\text{del}}$) and hub ($t_{\text{tol}}$) across a localized DFR loiter cylinder ($R_{\text{dfr}}$) located distance $D_{\text{hub}}$ from the hub:
  $$f_{\text{dfr}} = f_{\text{tol,dfr}} + f_{\text{del,dfr}} + f_{\text{transit,dfr}} \implies V_{\text{ops}} = \frac{V_{\text{dfr}}}{f_{\text{dfr}}}$$

### E. Cross-Sectional Capture Area ($A_x$)
- **Physical Contact (Silhouette Area):** $A_x = 1.0\text{ m}^2$ (baseline default).
- **Physical Contact (Bounding Box Envelope):** For a $3.0\text{ m} \times 0.5\text{ m}$ delivery drone and a $0.254\text{ m} \times 0.076\text{ m}$ DFR drone:
  $$A_{x,\text{bbox}} = (3.0 + 0.254) \times (0.5 + 0.076) = \mathbf{1.874\text{ m}^2}$$
- **sNMAC (Near Midair Collision Buffer):** Contact $+ 5\text{ m}$ horizontal $+ 1\text{ m}$ vertical buffer:
  $$A_{x,\text{sNMAC}} = (3.254 + 10.0) \times (0.576 + 2.0) = 13.254\text{ m} \times 2.576\text{ m} \approx \mathbf{34.14\text{ m}^2}$$

---

## 3. Comparison with the Sachs Model v2 (`../sachs_model/v2`)

When comparing results between the Sachs Model ([combined_airspace_risk_tool.html](../sachs_model/v2/combined_airspace_risk_tool.html)) and EBSM ([model.html](model.html)):

1. **Sachs UI Upper Bound vs. Point Estimate:**
   - In `combined_airspace_risk_tool.html`, switching to Contact activates `p_contact_upper_bound_USED` (a conservative 95% CI upper bound marked `"UPPER-BOUND PLACEHOLDER"`), yielding **$0.411\text{ coll/year}$** ($P_{\text{daily}} = 1.126 \times 10^{-3}$).
   - The true Sachs Monte Carlo point estimate is **$0.1814\text{ coll/year}$** ($2.27\times$ lower than the UI display).
2. **Preset Alignment (`sachs_v2_reference`):**
   - The preset in `model.html` is configured with $T_N = -15\text{ min}$ (continuous traffic matching the Sachs simulation), Out-and-Back $V_{\text{ops}} = 2.657 \times 10^{10}\text{ m}^3$ ($R_{\text{dfr}}=300\text{m}, D_{\text{hub}}=3\text{mi}$), and $A_x = 1.87\text{ m}^2$ (bounding box envelope).
   - This produces **$0.1873\text{ coll/year}$**, which matches the Sachs point estimate ($0.1814\text{ coll/year}$) within **$3.2\%$**.
3. **Comprehensive Report:** Refer to [comparison.md](../comparison.md) for full mathematical bridges and cross-comparison tables.

---

## 4. Development & Verification Guidelines

### Running Tests & Verification
- **Fast Integrity & Physics Verification (< 0.1s):**
  ```bash
  python3 verify_model.py
  ```
  Verifies HTML5 tag structure, DOM element IDs, unit conversion scaling, AGM elliptic integrals, and mathematical parity for all presets and multi-phase weighting.
- **Targeted HTML Model Tests (Pytest):**
  ```bash
  uv run --index https://pypi.org/simple pytest tests/test_model_html.py
  ```
- **Full Test Suite:**
  ```bash
  uv run --index https://pypi.org/simple pytest tests/
  ```
  *(Note: `test_find_largest_area.py` executes heavy 3D mesh and Minkowski silhouette searches over fine angular grids and takes ~30–60s).*

### Rules & Conventions When Editing `model.html`
1. **Zero External Runtime Dependencies:** `model.html` must remain fully functional as a self-contained local file. Do not introduce CDN scripts or external stylesheets.
2. **DOM ID Consistency:** Every ID accessed via `document.getElementById(...)` must exist in the HTML. Run `python3 verify_model.py` after any edits to check binding integrity.
3. **Number Formatting & Significant Figures:** Always use `formatSig3(...)` or `formatCleanNumber(...)` to maintain consistent 3-significant-figure readouts across KPI outputs and intermediate tables (e.g. `1.08`, `23.2`, `465`, `5.21 Years`). When rendering scientific notation, assign via `.innerHTML = formatSig3(...)` to properly format `<sup>` exponents.
4. **Terminology & Functional Phase Naming:**
   - Standard functional names:
     - Delivery phases: `"Ascend in place"`, `"Descend in place"`, `"Cruise with oscillation"`.
     - DFR phases: `"Ascend in place"`, `"Descend in place"`, `"Cruise & loiter"`.
   - Use `getPhaseFunctionalName(phase, isDfr)` to keep phase titles consistent across insertion, deletion, and reordering.
   - Use the standard term **"Out-and-Back"** (not "In-and-Back") for hub-and-spoke delivery topologies.
5. **Two-Way State Synchronization & Duration Locking:**
   - Universal flight duration inputs ($T_A$, $T_B$) and the total phase durations must remain in two-way synchronization.
   - Phase cards support duration locking (`🔒 Locked` / `🔓 Unlocked`). When $T_A$ or $T_B$ is edited directly in universal inputs, duration changes must be proportionally redistributed *only* across unlocked phases, preserving locked phases. At least one phase must remain unlocked per mission.
6. **Cross-Sectional Area ($A_x$) Matrix:**
   - Allow $A_x = 0.0\text{ m}^2$ (which zeroes out collision risk for non-interacting altitude bands / phase combinations).
   - Rows in the regime interaction table are ordered strictly by **descending weight $w_{ij}$** so dominant interactions appear first.
   - Regimes with negligible weight ($w_{ij} \le 10^{-12}$) are omitted from the table to avoid clutter.
   - The "Collisions / DFR Flight" column is color-coded using a continuous linear HSL hue mapping from theme blue ($210^\circ$) at zero to coral red ($0^\circ$) at the maximum.
7. **Flight Profiles Visualization (SVG):**
   - Both Delivery (blue) and DFR (red) profiles are overlaid on a shared horizontal time axis starting at $t=0$, spanning $T_{\max} = \max(T_B, T_N + T_A)$.
   - DFR profile start time is offset by notice period $T_N$, marked with a vertical dashed launch line.
   - Dynamic vertical scale ($Z_{\max}$) is calculated from all phase altitudes and climb heights, ensuring full ascent/cruise/descent trajectories (including descent touchdown) remain completely visible.
   - Phase lists are collapsible beneath the profile plot via a toggle button (`⚙️ Flight Phase Details ▼ / ▲`).
8. **URL Query Serialization Protocol:**
   - Query format: `tn`, `ta`, `tb`, `ra`, `rb`, `vops`, `del_phases`, `dfr_phases`, `ax`.
   - Phase encoding:
     - Vertical: `v:<direction>:<vz>:<dz>:<duration>`
     - Cruise: `c:<vh>:<H>:<F>:<duration>`
   - `deserializeQueryToState` handles all conversions, supports flexible units and URL pasting into the load input bar.
9. **Documentation Structure & Separation:**
   - Keep [README.md](README.md) high-level, clear, and concise (focusing on operational workflows, input parameters, formula summaries, and example walkthroughs).
   - Place all complete mathematical proofs, step-by-step calculus derivations, and integral evaluations in [derivations.md](derivations.md).
10. **Python CLI Execution Rule:**
    - When running verification or checks, avoid passing large HTML or script strings directly into Python command-line invocations via shell tools (which can cause terminal hangs). Instead, maintain executable verification files like `verify_model.py`.

