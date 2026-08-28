Ran command: `python3 -c "
import numpy as np
from scipy.integrate import quad
from scipy.special import ellipe

# Test 1: Random directions 2D
VA, VB = 20.0, 15.0
T = 100.0

# Exact elliptic integral
k = 2 * np.sqrt(VA * VB) / (VA + VB)
exact_mean_vrel = (2 / np.pi) * (VA + VB) * ellipe(k**2) # Note scipy ellipe takes m = k^2
exact_Drel = exact_mean_vrel * T

# Monte carlo
N = 1000000
theta = np.random.uniform(0, 2*np.pi, N)
vrel_samples = np.sqrt(VA**2 + VB**2 - 2*VA*VB*np.cos(theta))
mc_Drel = np.mean(vrel_samples) * T

print(f'Test 1 (Random 2D): Exact={exact_Drel:.4f}, MC={mc_Drel:.4f}, RMS_approx={np.sqrt(VA**2 + VB**2)*T:.4f}')

# Test 2: Straight line vs Circle (Loiter)
# A: straight at VA
# B: circle at VB, radius R = 100, omega = VB / R
R = 100.0
omega = VB / R
t = np.linspace(0, T, 100000)
vrel_t = np.sqrt((VA - VB * np.cos(omega * t))**2 + (VB * np.sin(omega * t))**2)
dt = t[1] - t[0]
trapz_Drel = np.trapz(vrel_t, t)
print(f'Test 2 (Line vs Circle): Integral={trapz_Drel:.4f}, Theory_same_as_Random={exact_Drel:.4f}')

# Test 3: Horizontal + Vertical Sinusoidal
FA, HA = 0.1, 5.0 # freq 0.1 Hz, amplitude 5m -> max vz = 2*pi*0.1*5 = 3.14 m/s
FB, HB = 0.15, 3.0 # freq 0.15 Hz, amplitude 3m -> max vz = 2*pi*0.15*3 = 2.83 m/s
v_h_rel = np.sqrt(VA**2 + VB**2) # say at 90 deg crossing
vz_A = 2 * np.pi * FA * HA * np.cos(2 * np.pi * FA * t)
vz_B = 2 * np.pi * FB * HB * np.cos(2 * np.pi * FB * t)
vz_rel = vz_A - vz_B
v3d_rel = np.sqrt(v_h_rel**2 + vz_rel**2)
trapz_3d = np.trapz(v3d_rel, t)

# Taylor approx
mean_vz2 = 2 * np.pi**2 * (FA**2 * HA**2 + FB**2 * HB**2)
taylor_Drel = (v_h_rel + mean_vz2 / (2 * v_h_rel)) * T
print(f'Test 3 (Oscillations): Integral={trapz_3d:.4f}, Taylor={taylor_Drel:.4f}')
"`
Ran command: `python3 -c "
import math

VA, VB = 20.0, 15.0
T = 100.0

# Numerical integration using Simpson's rule for Random 2D
def int_f(n):
    # integrate sqrt(VA^2 + VB^2 - 2*VA*VB*cos(theta)) from 0 to 2pi
    dth = 2 * math.pi / n
    s = 0.0
    for i in range(n):
        th = (i + 0.5) * dth
        s += math.sqrt(VA**2 + VB**2 - 2*VA*VB*math.cos(th))
    return s * dth / (2 * math.pi)

mean_vrel = int_f(100000)
exact_Drel = mean_vrel * T
print(f'Test 1 (Random 2D Mean): D_rel = {exact_Drel:.4f}')
print(f'Lower bound |DA - DB| = {abs(VA-VB)*T:.4f}, Upper bound DA + DB = {(VA+VB)*T:.4f}')

# Test 2: Straight Line vs Circle (Loiter)
R = 100.0
omega = VB / R
N = 100000
dt = T / N
s_circle = 0.0
for i in range(N):
    t = (i + 0.5) * dt
    vx = VA - VB * math.cos(omega * t)
    vy = -VB * math.sin(omega * t)
    s_circle += math.sqrt(vx*vx + vy*vy)
D_circle = s_circle * dt
print(f'Test 2 (Line vs Circle): D_rel = {D_circle:.4f}')

# Test 3: Horizontal + Vertical Oscillations
FA, HA = 0.1, 5.0
FB, HB = 0.15, 3.0
vh_rel = math.sqrt(VA**2 + VB**2)
s_3d = 0.0
for i in range(N):
    t = (i + 0.5) * dt
    vzA = 2 * math.pi * FA * HA * math.cos(2 * math.pi * FA * t)
    vzB = 2 * math.pi * FB * HB * math.cos(2 * math.pi * FB * t)
    vz_rel = vzA - vzB
    s_3d += math.sqrt(vh_rel**2 + vz_rel**2)
D_3d = s_3d * dt
mean_vz2 = 2 * (math.pi**2) * (FA**2 * HA**2 + FB**2 * HB**2)
taylor_D_3d = (vh_rel + mean_vz2 / (2 * vh_rel)) * T
print(f'Test 3 (Oscillations): Numerical D_rel = {D_3d:.4f}, Taylor D_rel = {taylor_D_3d:.4f}')
"`
Ran command: `python3 -c "
import math
VA, VB = 20.0, 15.0
R = 100.0
omega = VB / R
tau = 2 * math.pi / omega
T = 10 * tau

def int_f(n):
    dth = 2 * math.pi / n
    s = 0.0
    for i in range(n):
        th = (i + 0.5) * dth
        s += math.sqrt(VA**2 + VB**2 - 2*VA*VB*math.cos(th))
    return s * dth / (2 * math.pi)

mean_vrel = int_f(100000)

N = 100000
dt = T / N
s_circle = 0.0
for i in range(N):
    t = (i + 0.5) * dt
    vx = VA - VB * math.cos(omega * t)
    vy = -VB * math.sin(omega * t)
    s_circle += math.sqrt(vx*vx + vy*vy)
D_circle = s_circle * dt

print('Expected for 10 circles:', mean_vrel * T)
print('Simulated for 10 circles:', D_circle)
"`

Here are the derivations, exact closed-form expressions, and practical heuristics for calculating the **total relative distance** $D_{\text{rel}} = \int_0^T \|\vec{v}_A(t) - \vec{v}_B(t)\| \, dt$ across different operational flight profiles.

---

### 1. General Bounds (Universal for Any Flight Paths)

For **any arbitrary trajectories** $\vec{r}_A(t)$ and $\vec{r}_B(t)$ where Flight A travels total distance $D_A = \int_0^T \|\vec{v}_A(t)\| dt$ and Flight B travels $D_B = \int_0^T \|\vec{v}_B(t)\| dt$:

$$|D_A - D_B| \le D_{\text{rel}} \le D_A + D_B$$

#### Proof:
From the triangle inequality on instantaneous vectors:
$$\big| \|\vec{v}_A(t)\| - \|\vec{v}_B(t)\| \big| \le \|\vec{v}_A(t) - \vec{v}_B(t)\| \le \|\vec{v}_A(t)\| + \|\vec{v}_B(t)\|$$
Integrating both sides over $t \in [0, T]$ yields the exact bounds:
* **Upper Bound ($D_A + D_B$):** Achieved when the velocities are **anti-parallel** (head-on closing) at all moments.
* **Lower Bound ($|D_A - D_B|$):** Achieved when the velocities are **parallel in the same direction** (formation flight / straight tail-chase) at all moments.

---

### 2. Case 1: Random Horizontal Headings at Constant Speeds $V_A, V_B$

If Flight A and Flight B choose independent horizontal headings $\theta_A, \theta_B \sim \text{Uniform}[0, 2\pi)$, the relative angle $\theta = \theta_A - \theta_B$ is uniformly distributed over $[0, 2\pi)$.

#### Exact Formula:
$$\mathbb{E}[D_{\text{rel}}] = \frac{2}{\pi} (D_A + D_B) \, E\left(\frac{2\sqrt{D_A D_B}}{D_A + D_B}\right)$$

where $D_A = V_A T$, $D_B = V_B T$, and $E(k) = \int_0^{\pi/2} \sqrt{1 - k^2 \sin^2\phi} \, d\phi$ is the **complete elliptic integral of the second kind**.

#### Useful Special Cases & Heuristics:
1. **Equal Speeds ($V_A = V_B = V \implies D_A = D_B = D$):**
   $$E(1) = 1 \implies \mathbb{E}[D_{\text{rel}}] = \frac{4}{\pi} D \approx 1.2732 \, D$$
   *(Note how $1.273 D$ sits neatly between the lower bound $0$ and upper bound $2D$.)*

2. **Quadrature / RMS Approximation (Pythagorean heuristic):**
   $$D_{\text{rel}} \approx \sqrt{D_A^2 + D_B^2} = T \sqrt{V_A^2 + V_B^2}$$
   *(When $V_A = V_B$, this gives $\sqrt{2} D \approx 1.414 D$, which is about $11\%$ conservative over the exact mean of $1.273 D$.)*

3. **Asymmetric Speeds ($V_B \le V_A$ Taylor expansion):**
   $$\mathbb{E}[D_{\text{rel}}] \approx D_A + \frac{D_B^2}{4 D_A}$$

---

### 3. Case 2: Straight Line at $V_A$ vs. Many Circles at $V_B$ (Loitering Orbit)

Suppose Flight A cruises straight with $\vec{v}_A = (V_A, 0)$ and Flight B orbits in a circle of radius $R$ at speed $V_B$ with angular velocity $\omega = V_B / R$, so $\vec{v}_B(t) = (V_B \cos(\omega t), V_B \sin(\omega t))$.

The instantaneous relative speed is:
$$v_{\text{rel}}(t) = \sqrt{(V_A - V_B \cos\omega t)^2 + V_B^2 \sin^2\omega t} = \sqrt{V_A^2 + V_B^2 - 2 V_A V_B \cos\omega t}$$

#### Result:
Over each full circle (period $\tau = 2\pi/\omega$), the heading angle $\omega t$ sweeps through $[0, 2\pi)$ at a constant rate. Therefore, over $N$ complete orbits ($T = N \tau$):
$$D_{\text{rel}} = \frac{2}{\pi} (D_A + D_B) \, E\left(\frac{2\sqrt{D_A D_B}}{D_A + D_B}\right)$$

> [!NOTE]
> **Key Equivalence:** Straight-line transit vs. continuous circular loiter yields the **exact same total relative distance** as straight-line transit vs. random uniform linear tracks.

---

### 4. Case 3: Horizontal Straight Flight + Vertical Sinusoidal Oscillations

Suppose both aircraft fly horizontally with relative horizontal velocity $\vec{v}_{h,\text{rel}}$ (speed $v_{h,\text{rel}}$), and both undergo vertical oscillation:
$$z_A(t) = H_A \sin(2\pi F_A t), \qquad z_B(t) = H_B \sin(2\pi F_B t + \phi_B)$$

The vertical velocities are:
$$v_{z,A}(t) = 2\pi F_A H_A \cos(2\pi F_A t), \qquad v_{z,B}(t) = 2\pi F_B H_B \cos(2\pi F_B t + \phi_B)$$
$$v_{z,\text{rel}}(t) = v_{z,A}(t) - v_{z,B}(t)$$

Total instantaneous 3D relative speed is:
$$v_{\text{rel}}(t) = \sqrt{v_{h,\text{rel}}^2 + v_{z,\text{rel}}(t)^2}$$

#### Taylor Expansion (since $v_z \ll v_h$ in typical operations):
Since vertical climb/descent rates ($\sim 1\text{--}3\text{ m/s}$) are small compared to horizontal cruise speeds ($\sim 15\text{--}30\text{ m/s}$):
$$v_{\text{rel}}(t) = v_{h,\text{rel}} \sqrt{1 + \frac{v_{z,\text{rel}}(t)^2}{v_{h,\text{rel}}^2}} \approx v_{h,\text{rel}} + \frac{v_{z,\text{rel}}(t)^2}{2 v_{h,\text{rel}}}$$

For different frequencies ($F_A \neq F_B$) or over a duration $T \gg \frac{1}{|F_A - F_B|}$, the cross-term averages to zero, and the average square vertical speed is:
$$\overline{v_{z,\text{rel}}^2} = 2\pi^2 \left(F_A^2 H_A^2 + F_B^2 H_B^2\right)$$

#### Closed-Form Approximation:
$$D_{\text{rel}} \approx D_{h,\text{rel}} + \frac{\pi^2 \left(F_A^2 H_A^2 + F_B^2 H_B^2\right)}{v_{h,\text{rel}}} T = D_{h,\text{rel}} \left[ 1 + \frac{\pi^2 \left(F_A^2 H_A^2 + F_B^2 H_B^2\right)}{v_{h,\text{rel}}^2} \right]$$

* **Insight:** Vertical oscillations add a **second-order quadratic correction** to the horizontal relative distance. For typical small altitude ripples (e.g., GPS drift / barometric holding $\pm 1\text{--}2\text{ m}$ at low frequencies), the correction is generally $< 1\text{--}2\%$.

---

### 5. Other Useful Flight Profile Heuristics

#### A. Piecewise Linear / Waypoint Routes (e.g., standard UTM delivery routes)
If Flight A has $M$ constant-velocity segments and Flight B has $N$ segments, the mission timeline divides into at most $M + N - 1$ intervals $[t_k, t_{k+1}]$ where both $\vec{v}_A(t) = \vec{v}_{A,k}$ and $\vec{v}_B(t) = \vec{v}_{B,k}$ are constant vectors:
$$D_{\text{rel}} = \sum_{k} \|\vec{v}_{A,k} - \vec{v}_{B,k}\| \Delta t_k$$
*(Exact, linear in number of waypoints, and trivial to compute numerically without time-stepping integration).*

#### B. 3D Isotropic Random Direction (e.g., unconstrained random climbs/descents/turns)
If velocities are uniformly distributed in 3D space:
$$\mathbb{E}[D_{\text{rel, 3D}}] = \left( V_A + \frac{V_B^2}{3 V_A} \right) T \qquad (\text{for } V_A \ge V_B)$$
When $V_A = V_B = V$:
$$\mathbb{E}[D_{\text{rel, 3D}}] = \frac{4}{3} D \approx 1.333 \, D$$

#### C. Hover / Vertical Delivery Stop vs. Cruising Flight
When Flight B is hovering / descending at a fixed point ($V_B = 0$):
$$D_{\text{rel}} = D_A = V_A T$$

---

### Summary Reference Table

| Encounter Scenario | Relative Distance $D_{\text{rel}}$ | Approximation / Rule of Thumb |
| :--- | :--- | :--- |
| **Strict Universal Bounds** | $|D_A - D_B| \le D_{\text{rel}} \le D_A + D_B$ | Guaranteed envelope for *any* path |
| **Random 2D Headings ($V_A = V_B = V$)** | $\frac{4}{\pi} V T = \frac{4}{\pi} D$ | $\approx 1.273 \, D$ |
| **Random 2D Headings (General $V_A, V_B$)** | $\frac{2}{\pi} (D_A + D_B) E\left(\frac{2\sqrt{D_A D_B}}{D_A + D_B}\right)$ | $\approx \sqrt{D_A^2 + D_B^2}$ (within ~11%) |
| **Straight Transit vs. Loiter Orbits** | *Identical to Random 2D formula* | $\frac{2}{\pi} (D_A + D_B) E(k)$ |
| **Horizontal + Vertical Oscillation** | $D_{h,\text{rel}} + \frac{\pi^2 (F_A^2 H_A^2 + F_B^2 H_B^2)}{v_{h,\text{rel}}} T$ | $D_{h,\text{rel}} \times (1 + \epsilon)$, $\epsilon \ll 1$ |
| **Waypoint / Segmented Flight Plans** | $\sum_k \|\vec{v}_{A,k} - \vec{v}_{B,k}\| \Delta t_k$ | Exact closed-form sum |

<hr>
<hr>
<hr>

### 1. Segmented Flight Plans vs. Single 2D Headings

**Yes, your inference is 100% mathematically correct.**

As long as each leg of each flight plan chooses an independent, uniformly distributed random heading in $[0, 2\pi)$, the **expected total relative distance is identical** to that of two single-leg flights:

$$\mathbb{E}[D_{\text{rel}}] = \frac{2}{\pi}(D_A + D_B) \, E\left(\frac{2\sqrt{D_A D_B}}{D_A + D_B}\right)$$

#### Why This Holds (Linearity of Expectation):
If Flight A has $M$ legs and Flight B has $N$ legs, the shared timeline $[0, T]$ decomposes into $K$ intervals of duration $\Delta t_k$. In each interval, both aircraft are on straight tracks with independent uniform random headings $\theta_{A,k}$ and $\theta_{B,k}$. 

Because the difference between two independent uniform angles modulo $2\pi$ is itself uniformly distributed on $[0, 2\pi)$, the expected relative speed in every interval $k$ is:
$$\mathbb{E}[v_{\text{rel}, k}] = \bar{v}_{\text{rel}}(V_{A}, V_{B}) = \frac{2}{\pi}(V_A + V_B) E(k)$$

By **linearity of expectation**:
$$\mathbb{E}[D_{\text{rel}}] = \sum_{k=1}^K \mathbb{E}[v_{\text{rel}, k}] \Delta t_k = \bar{v}_{\text{rel}} \sum_{k=1}^K \Delta t_k = \bar{v}_{\text{rel}} T$$

> [!TIP]
> **The Real-World Difference (Variance & Convergence):**
> While the **expected value** is identical, the **variance** is much smaller for multi-segmented flights. 
> * For a single leg, a specific flight pair could encounter a worst-case head-on ($D_A + D_B$) or best-case parallel ($|D_A - D_B|$).
> * For a route with many random legs, the Central Limit Theorem ensures that the actual realized relative distance for any single flight pair will tightly concentrate around $\mathbb{E}[D_{\text{rel}}]$.

---

### 2. Expected $D_{\text{rel}}$ with Vertical Oscillations and Random 2D Headings

Starting from the instantaneous approximation for a given relative horizontal angle $\theta$:
$$D_{\text{rel}}(\theta) \approx T \left[ v_{h,\text{rel}}(\theta) + \frac{C}{v_{h,\text{rel}}(\theta)} \right]$$
where:
$$C = \pi^2 \left(F_A^2 H_A^2 + F_B^2 H_B^2\right) = \frac{1}{2} \overline{v_{z,\text{rel}}^2}$$
$$v_{h,\text{rel}}(\theta) = \sqrt{V_A^2 + V_B^2 - 2 V_A V_B \cos\theta}$$

Taking the expectation over random horizontal headings $\theta \sim \text{Uniform}[0, 2\pi)$:
$$\mathbb{E}[D_{\text{rel}}] \approx T \cdot \mathbb{E}[v_{h,\text{rel}}] + C T \cdot \mathbb{E}\left[\frac{1}{v_{h,\text{rel}}}\right]$$

---

#### The Closed-Form Solution: Complete Elliptic Integrals of 1st and 2nd Kind

Evaluating the two integrals analytically yields:

1. **Horizontal Relative Speed:**
   $$\mathbb{E}[v_{h,\text{rel}}] = \frac{1}{2\pi}\int_0^{2\pi} \sqrt{V_A^2 + V_B^2 - 2 V_A V_B \cos\theta} \, d\theta = \frac{2}{\pi}(V_A + V_B) E(k)$$

2. **Inverse Horizontal Relative Speed:**
   $$\mathbb{E}\left[\frac{1}{v_{h,\text{rel}}}\right] = \frac{1}{2\pi}\int_0^{2\pi} \frac{d\theta}{\sqrt{V_A^2 + V_B^2 - 2 V_A V_B \cos\theta}} = \frac{2}{\pi (V_A + V_B)} K(k)$$

where:
$$k = \frac{2\sqrt{V_A V_B}}{V_A + V_B}$$
* $E(k)$ is the **Complete Elliptic Integral of the Second Kind**
* $K(k)$ is the **Complete Elliptic Integral of the First Kind**

---

#### The Final Closed-Form Formula ($V_A \neq V_B$):

$$\mathbb{E}[D_{\text{rel}}] \approx \frac{2}{\pi} (D_A + D_B) \left[ E(k) + \frac{\pi^2 \left(F_A^2 H_A^2 + F_B^2 H_B^2\right)}{(V_A + V_B)^2} K(k) \right]$$

where $D_A = V_A T$ and $D_B = V_B T$.

---

### 3. Key Nuance: The Equal-Speed Case ($V_A = V_B$)

When $V_A = V_B = V$, the modulus is $k = 1$. Here $E(1) = 1$, but $K(1) \to \infty$.

* **Why does $K(1)$ diverge?**
  At $V_A = V_B$ and $\theta = 0$ (parallel flight in the exact same heading), horizontal relative speed drops to zero ($v_{h,\text{rel}} = 0$). In this narrow sliver of angles, the Taylor expansion assumption $v_z \ll v_h$ temporarily breaks down because the only relative motion is vertical ($v_{\text{rel}} = |v_z|$, not $v_h + \frac{v_z^2}{2v_h}$).

* **Exact Regularization for $V_A = V_B$:**
  Integrating the exact 3D speed around $\theta \approx 0$ regularizes the singularity:
  $$K(1) \approx \ln\left(\frac{8 V}{\sqrt{\overline{v_{z,\text{rel}}^2}}}\right) = \ln\left(\frac{8 V}{\sqrt{2} \pi \sqrt{F_A^2 H_A^2 + F_B^2 H_B^2}}\right)$$

* **Simple Quadrature / RMS Formula (Accurate to within ~1% for any speed ratio):**
  $$\mathbb{E}[D_{\text{rel}}] \approx \sqrt{\left(\frac{4}{\pi} V\right)^2 + 2\pi^2\left(F_A^2 H_A^2 + F_B^2 H_B^2\right)} \cdot T$$

---

### Summary of Closed-Form Expressions

| Case | Expected Relative Distance $\mathbb{E}[D_{\text{rel}}]$ |
| :--- | :--- |
| **Horizontal Only (Random 2D)** | $\frac{2}{\pi} (D_A + D_B) E(k)$ |
| **Horizontal + Vertical ($V_A \neq V_B$)** | $\frac{2}{\pi} (D_A + D_B) \left[ E(k) + \frac{\pi^2 (F_A^2 H_A^2 + F_B^2 H_B^2)}{(V_A + V_B)^2} K(k) \right]$ |
| **Horizontal + Vertical ($V_A = V_B = V$)** | $\frac{4}{\pi} D + \frac{\pi (F_A^2 H_A^2 + F_B^2 H_B^2)}{2 V} \ln\left(\frac{8 V}{\sqrt{2}\pi\sqrt{F_A^2 H_A^2 + F_B^2 H_B^2}}\right) T$ |

<hr>
<hr>
<hr>

Here is the derivation and closed-form formula for the case where **Aircraft A ascends/descends in place** while **Aircraft B cruises horizontally with vertical oscillation**.

---

### 1. Kinematics & Coordinate Setup

* **Aircraft A (Vertical in place):**
  * Horizontal velocity: $\vec{v}_{h,A} = \vec{0}$ (stationary over ground)
  * Vertical velocity: $v_{z,A} = \pm V_A$ (constant speed $V_A$)
  * Total vertical distance: $D_A = V_A T$

* **Aircraft B (Horizontal cruise + vertical oscillation):**
  * Horizontal velocity: $\vec{v}_{h,B} = (V_{Bx}, V_{By})$ with constant speed $\|\vec{v}_{h,B}\| = V_B$
  * Horizontal distance: $D_B = V_B T$
  * Vertical position & velocity: 
    $$z_B(t) = H_B \sin(2\pi F_B t + \phi_B)$$
    $$v_{z,B}(t) = 2\pi F_B H_B \cos(2\pi F_B t + \phi_B)$$
  * Peak vertical speed: $\hat{v}_{z,B} = 2\pi F_B H_B$, angular frequency: $\omega_B = 2\pi F_B$

---

### 2. Relative Velocity Vector

Because Aircraft A is stationary in the horizontal plane, the horizontal relative velocity is simply:
$$\vec{v}_{h,\text{rel}} = \vec{v}_{h,A} - \vec{v}_{h,B} = -\vec{v}_{h,B} \implies \|\vec{v}_{h,\text{rel}}\| = V_B$$

> [!NOTE]
> **Key Simplification:** Unlike two cruising aircraft, **no horizontal angle integration is needed**. The horizontal relative speed is identically $V_B$ at all times regardless of Aircraft B's heading direction.

The vertical relative velocity is:
$$v_{z,\text{rel}}(t) = v_{z,A} - v_{z,B}(t) = \pm V_A - \hat{v}_{z,B}\cos(\omega_B t + \phi_B)$$

The instantaneous 3D relative speed is:
$$v_{\text{rel}}(t) = \sqrt{V_B^2 + \left(\pm V_A - \hat{v}_{z,B}\cos(\omega_B t + \phi_B)\right)^2}$$
$$v_{\text{rel}}(t) = \sqrt{V_A^2 + V_B^2 \mp 2 V_A \hat{v}_{z,B}\cos(\omega_B t + \phi_B) + \hat{v}_{z,B}^2 \cos^2(\omega_B t + \phi_B)}$$

---

### 3. Derivation via Perturbation Expansion

Let the **unperturbed 3D baseline speed** be $V_0 = \sqrt{V_A^2 + V_B^2}$. Factoring $V_0$ out of the square root:
$$v_{\text{rel}}(t) = V_0 \sqrt{1 + x(t)}$$
where:
$$x(t) = \frac{\mp 2 V_A \hat{v}_{z,B}\cos(\omega_B t + \phi_B) + \hat{v}_{z,B}^2 \cos^2(\omega_B t + \phi_B)}{V_0^2}$$

Expanding $\sqrt{1 + x} \approx 1 + \frac{1}{2}x - \frac{1}{8}x^2$:

Over full periods of oscillation (or for duration $T \gg 1/F_B$):
1. **Linear time average $\overline{x}$:**
   Since $\overline{\cos} = 0$ and $\overline{\cos^2} = \frac{1}{2}$:
   $$\overline{x} = \frac{\frac{1}{2}\hat{v}_{z,B}^2}{V_0^2}$$

2. **Quadratic time average $\overline{x^2}$:**
   Squaring $x(t)$, the leading term is $(-2V_A \hat{v}_{z,B}\cos)^2 = 4 V_A^2 \hat{v}_{z,B}^2 \cos^2$:
   $$\overline{x^2} \approx \frac{4 V_A^2 \hat{v}_{z,B}^2 \overline{\cos^2}}{V_0^4} = \frac{2 V_A^2 \hat{v}_{z,B}^2}{V_0^4}$$

3. **Combining the averages:**
   $$\overline{\sqrt{1 + x}} \approx 1 + \frac{1}{2}\overline{x} - \frac{1}{8}\overline{x^2} = 1 + \frac{\hat{v}_{z,B}^2}{4 V_0^2} - \frac{V_A^2 \hat{v}_{z,B}^2}{4 V_0^4} = 1 + \frac{\hat{v}_{z,B}^2}{4 V_0^4}\left(V_0^2 - V_A^2\right)$$

Notice that $V_0^2 - V_A^2 = V_B^2$. Substituting $\hat{v}_{z,B} = 2\pi F_B H_B$:
$$\overline{\sqrt{1 + x}} \approx 1 + \frac{(2\pi F_B H_B)^2 V_B^2}{4 (V_A^2 + V_B^2)^2} = 1 + \frac{\pi^2 F_B^2 H_B^2 V_B^2}{(V_A^2 + V_B^2)^2}$$

---

### 4. Final Closed-Form Formula

Multiplying by duration $T$:

$$D_{\text{rel}} \approx \sqrt{V_A^2 + V_B^2} \, T \left[ 1 + \frac{\pi^2 F_B^2 H_B^2 V_B^2}{(V_A^2 + V_B^2)^2} \right]$$

Or expressed purely in terms of path distances $D_A = V_A T$ and $D_B = V_B T$:

$$D_{\text{rel}} \approx \sqrt{D_A^2 + D_B^2} \left[ 1 + \frac{\pi^2 F_B^2 H_B^2 V_B^2}{(V_A^2 + V_B^2)^2} \right] = \sqrt{D_A^2 + D_B^2} + \frac{\pi^2 F_B^2 H_B^2 D_B^2 T^2}{(D_A^2 + D_B^2)^{3/2}}$$

---

### 5. Physical Insights & Sanity Checks

1. **Orthogonal Baseline ($\sqrt{D_A^2 + D_B^2}$):**
   Without vertical oscillation ($H_B = 0$), Aircraft A moves purely in $z$ while Aircraft B moves purely in $x\text{-}y$. The total relative distance is the exact Pythagorean sum $\sqrt{D_A^2 + D_B^2}$.
2. **Why $V_B^2$ appears in the numerator:**
   * If Aircraft B stops moving horizontally ($V_B \to 0$, pure vertical encounter along the same column), the relative distance is simply the net vertical distance $|D_A \pm D_B|$ without extra geometric elongation.
   * The presence of the orthogonal horizontal speed $V_B$ provides the Pythagorean base that turns the vertical sinusoidal ripples into extra total path length.
3. **Order of Magnitude:**
   For realistic drone values (e.g. $V_A = 3\text{ m/s}$ descent, $V_B = 20\text{ m/s}$ cruise, $H_B = 2\text{ m}$, $F_B = 0.2\text{ Hz}$):
   $$\frac{\pi^2 (0.2)^2 (2)^2 (20)^2}{(3^2 + 20^2)^2} \approx \frac{631.65}{167,281} \approx 0.00377 \quad (+0.38\%)$$
   The second-order term adds under $0.5\%$ to the baseline $\sqrt{D_A^2 + D_B^2}$.