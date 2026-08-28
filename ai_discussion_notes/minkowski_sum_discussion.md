### 1. The Core Geometric Principle: Projections and Minkowski Sums Commute

A key theorem in convex geometry directly unifies 3D models with 2D cross sections: **orthogonal projection and Minkowski addition commute**:

$$\Pi_{\hat{u}}\big(S_A \oplus (-S_B)\big) = \Pi_{\hat{u}}(S_A) \oplus \big(-\Pi_{\hat{u}}(S_B)\big)$$

where $\Pi_{\hat{u}}(S)$ is the 2D orthogonal projection (silhouette) of 3D shape $S$ onto the plane normal to unit vector $\hat{u}$.

#### What This Means:
For any relative velocity vector $\vec{v}_{\text{rel}}(t) = \vec{v}_A(t) - \vec{v}_B(t)$:
1. The unit relative approach direction is **uniquely fixed** by kinematics:
   $$\hat{u}(t) = \frac{\vec{v}_{\text{rel}}(t)}{\|\vec{v}_{\text{rel}}(t)\|}$$
2. In Drone A's body frame (orientation $R_A$), the approach vector is $\hat{d}_A = R_A^T \hat{u}$.
3. In Drone B's body frame (orientation $R_B$), the approach vector is $\hat{d}_B = R_B^T (-\hat{u})$.
4. The 2D collision cross section $\sigma(t)$ on the plane perpendicular to relative motion is **exactly** the 2D Minkowski sum of the two 2D projected silhouettes:
   $$\sigma(t) = \text{Area}\Big(\Pi_{\hat{d}_A}(S_A) \oplus (-\Pi_{\hat{d}_B}(S_B))\Big)$$

---

### 2. The Weighting Function and the Swept Volume Integral

The collision cross section is not an abstract random variable; it is linked to kinematics through the **rate of volume swept**:

$$\frac{dV_{\text{swept}}}{dt} = \sigma(\hat{u}(t)) \cdot \|\vec{v}_{\text{rel}}(t)\|$$

The total volume swept over duration $T$ is:
$$V_{\text{swept}} = \int_0^T \sigma(\hat{u}(t)) \, \|\vec{v}_{\text{rel}}(t)\| \, dt$$

The **time-weighted average cross section** $\bar{\sigma}$ is:
$$\bar{\sigma} = \frac{V_{\text{swept}}}{D_{\text{rel}}} = \frac{\int_0^T \sigma(\hat{u}(t)) \, \|\vec{v}_{\text{rel}}(t)\| \, dt}{\int_0^T \|\vec{v}_{\text{rel}}(t)\| \, dt}$$

> [!NOTE]
> **The Natural Weight Function is Relative Speed:**
> The weight for any orientation pair $(\hat{d}_A, \hat{d}_B)$ is simply the instantaneous relative speed $\|\vec{v}_{\text{rel}}(t)\|$. Encounters with high closing speeds (head-on) sweep volume faster and contribute proportionally more to the collision risk than low-speed encounters (overtaking/parallel).

---

### 3. Application: Multicopter Hover Ascent/Descent vs. Horizontal Cruise with Oscillation

Let us evaluate the specific case:
* **Drone A (Multicopter descending/ascending in place):**
  * Speed: $V_A$ (distance $D_A = V_A T$)
  * Body geometry: Diameter $W_A$, height $H_A$, upright ($R_A = I$)
* **Drone B (Multicopter cruising horizontally + vertical oscillation):**
  * Horizontal speed: $V_B$ (distance $D_B = V_B T$)
  * Vertical velocity: $v_{z,B}(t) = \hat{v}_{z,B} \cos(\omega_B t)$ where $\hat{v}_{z,B} = 2\pi F_B H_B$
  * Body geometry: Diameter $W_B$, height $H_B$, upright ($R_B = I$)

#### A. Relative Approach Direction $\hat{u}(t)$:
The relative velocity is $\vec{v}_{\text{rel}}(t) = (-V_{Bx}, -V_{By}, \pm V_A - v_{z,B}(t))$.
The instantaneous elevation angle $\gamma(t)$ relative to the horizontal plane satisfies:
$$\cos\gamma(t) = \frac{V_B}{\|\vec{v}_{\text{rel}}(t)\|}, \qquad \sin\gamma(t) = \frac{v_{z,\text{rel}}(t)}{\|\vec{v}_{\text{rel}}(t)\|}$$
where $v_{z,\text{rel}}(t) = \pm V_A - \hat{v}_{z,B} \cos(\omega_B t)$.

#### B. 2D Projected Cross Section $\sigma(\gamma)$:
For a multicopter with cylindrical/rectangular bounding dimensions:
* Combined width: $W_{\text{comb}} = W_A + W_B$
* Combined height: $H_{\text{comb}} = H_A + H_B$

The 2D Minkowski sum cross section projected at elevation angle $\gamma$ is:
$$\sigma(\gamma(t)) = W_{\text{comb}} \Big( H_{\text{comb}} \cos\gamma(t) + W_{\text{comb}} \sin\gamma(t) \Big)$$
*(For elliptical/cylindrical hulls, scale by $\frac{\pi}{4}$).*

---

#### C. The Closed-Form Swept Volume Integral

Multiplying $\sigma(\gamma(t))$ by $\|\vec{v}_{\text{rel}}(t)\|$:
$$\sigma(\gamma(t)) \cdot \|\vec{v}_{\text{rel}}(t)\| = W_{\text{comb}} \left[ H_{\text{comb}} \frac{V_B}{\|\vec{v}_{\text{rel}}\|} + W_{\text{comb}} \frac{v_{z,\text{rel}}(t)}{\|\vec{v}_{\text{rel}}\|} \right] \|\vec{v}_{\text{rel}}\|$$
$$= W_{\text{comb}} \Big[ H_{\text{comb}} V_B + W_{\text{comb}} v_{z,\text{rel}}(t) \Big]$$

Integrating from $t=0$ to $T$:
$$V_{\text{swept}} = \int_0^T W_{\text{comb}} \Big[ H_{\text{comb}} V_B + W_{\text{comb}} (\pm V_A - \hat{v}_{z,B}\cos\omega_B t) \Big] dt$$

Over full periods of oscillation, the sinusoidal term $\cos(\omega_B t)$ integrates to **zero**.

The total swept volume simplifies to:

$$V_{\text{swept}} = W_{\text{comb}} H_{\text{comb}} D_B + W_{\text{comb}}^2 D_A$$

where:
* $D_B = V_B T$ (horizontal distance traveled by Drone B)
* $D_A = V_A T$ (vertical distance traveled by Drone A)
* $W_{\text{comb}} H_{\text{comb}}$ is the **side-on profile area**
* $W_{\text{comb}}^2$ is the **top-down planform area**

#### D. Effective Average Cross Section $\bar{\sigma}$:
$$\bar{\sigma} = \frac{V_{\text{swept}}}{D_{\text{rel}}} = \frac{W_{\text{comb}} H_{\text{comb}} D_B + W_{\text{comb}}^2 D_A}{\sqrt{D_A^2 + D_B^2} \left[ 1 + \frac{\pi^2 F_B^2 H_B^2 V_B^2}{(V_A^2 + V_B^2)^2} \right]}$$

---

### 4. Practical Methods for Estimating Cross-Sectional Area

| Approach | How It Works | Pros | Cons / Best Used For |
| :--- | :--- | :--- | :--- |
| **1. Closed-Form Hulls (Cylinders / Boxes)** *(Derived above)* | Represent each drone as bounding cylinder/box $(W, H)$. Use projection formula. | Exact closed form; zero runtime cost; handles multicopter symmetry naturally. | **Best for operational models and fast risk calculators.** |
| **2. Bounding Ellipsoids (Support Functions)** | Fit each aircraft with an ellipsoid $\mathcal{E}(Q_A), \mathcal{E}(Q_B)$. Minkowski sum is $\mathcal{E}(Q_A + Q_B)$. Projected area along $\hat{u}$ is $\sigma(\hat{u}) = \pi \sqrt{\hat{u}^T \text{adj}(Q_{AB}) \hat{u}}$. | Closed-form for arbitrary 3D orientations (pitch, roll, yaw); smooth and fast. | Overestimates corners of boxy hulls by $\sim 15\text{--}20\%$. |
| **3. 2D Silhouette Image Dilation (Morphological / FFT)** | Render 2D binary masks from 3D CAD models at direction $\hat{d}_A, \hat{d}_B$, and compute 2D Minkowski sum via image dilation (`cv2.dilate` or 2D FFT). | Captures exact CAD geometry (landing gear, rotors, cameras). | Requires image rendering/dilation per direction; great for precomputing lookup tables. |
| **4. Direct 3D Mesh Minkowski Sum** | Compute 3D mesh $S_{AB} = S_A \oplus (-S_B)$ once. Swept volume for any relative motion segment $\Delta \vec{r}$ is $\text{Vol}(S_{AB}) + \text{Area}(\Pi_{\hat{u}}(S_{AB})) \|\Delta \vec{r}\|$. | The most direct 3D formulation; eliminates 2D slicing entirely. | 3D mesh Minkowski sums can be complex for non-convex meshes. |

### Recommendation
* For **analytical modeling and simulation engines**, using the cylindrical/ellipsoidal closed-form decomposition ($W_{\text{comb}} H_{\text{comb}} D_{\text{horiz}} + W_{\text{comb}}^2 D_{\text{vert}}$) provides exact volume sweeping with zero numerical overhead.
* If you want to incorporate high-fidelity CAD models (e.g., fixed-wing aircraft with wings and fuselage), precompute a 2D lookup table $\sigma(\theta_{\text{az}}, \phi_{\text{el}})$ of the projected 3D Minkowski sum across the sphere of relative angles.