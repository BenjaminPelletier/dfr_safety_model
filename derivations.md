# Derivations of formulas

This document contains detailed mathematical derivations for the relative velocity, swept volume, and strategic mitigation formulas used in the DFR safety model.  Note that the derivation documentation on this page is AI-generated and has not been verified by a human.

---

## Relative velocity

### Cruise within a horizontal plane

Suppose Aircraft A and Aircraft B are both cruising in the horizontal plane at constant speeds $V_A$ and $V_B$, with independent headings $\theta_A, \theta_B \sim \text{Uniform}[0, 2\pi)$.

The velocity vectors are:

$$\vec{v}_A = (V_A \cos\theta_A, \, V_A \sin\theta_A, \, 0)$$
$$\vec{v}_B = (V_B \cos\theta_B, \, V_B \sin\theta_B, \, 0)$$

The instantaneous relative velocity vector is $\vec{v}_{\text{rel}} = \vec{v}_A - \vec{v}_B$, with magnitude:

$$v_{\text{rel}}(\theta) = \|\vec{v}_A - \vec{v}_B\| = \sqrt{V_A^2 + V_B^2 - 2 V_A V_B \cos\theta}$$

where $\theta = \theta_A - \theta_B$. Because $\theta_A$ and $\theta_B$ are independent and uniformly distributed on $[0, 2\pi)$, the difference angle $\theta$ (modulo $2\pi$) is also uniformly distributed on $[0, 2\pi)$.

The expected relative speed is obtained by integrating over $\theta \in [0, 2\pi)$:

$$\mathbb{E}[v_{\text{rel}}] = \frac{1}{2\pi} \int_0^{2\pi} \sqrt{V_A^2 + V_B^2 - 2 V_A V_B \cos\theta} \, d\theta$$

By symmetry about $\pi$:

$$\mathbb{E}[v_{\text{rel}}] = \frac{1}{\pi} \int_0^{\pi} \sqrt{V_A^2 + V_B^2 - 2 V_A V_B \cos\theta} \, d\theta$$

We apply the trigonometric identity $\cos\theta = 2\sin^2\phi - 1$ via the change of variables $\theta = \pi - 2\phi$ (where $d\theta = -2 d\phi$, and as $\theta$ goes from $0$ to $\pi$, $\phi$ goes from $\pi/2$ to $0$):

$$V_A^2 + V_B^2 - 2 V_A V_B \cos\theta = V_A^2 + V_B^2 + 2 V_A V_B (1 - 2\sin^2\phi) = (V_A + V_B)^2 \left( 1 - \frac{4 V_A V_B}{(V_A + V_B)^2} \sin^2\phi \right)$$

Letting the elliptic modulus be $k = \frac{2\sqrt{V_A V_B}}{V_A + V_B} \le 1$:

$$\mathbb{E}[v_{\text{rel}}] = \frac{1}{\pi} \int_0^{\pi/2} (V_A + V_B) \sqrt{1 - k^2 \sin^2\phi} \, (2 d\phi) = \frac{2}{\pi} (V_A + V_B) \int_0^{\pi/2} \sqrt{1 - k^2 \sin^2\phi} \, d\phi$$

Recognizing the complete elliptic integral of the second kind, $E(k) = \int_0^{\pi/2} \sqrt{1 - k^2 \sin^2\phi} \, d\phi$:

$$\mathbb{E}[v_{\text{rel}}] = \frac{2}{\pi} (V_A + V_B) \, E(k)$$

Multiplying by encounter duration $T$, the expected total relative distance is:

$$\mathbb{E}[D_{\text{rel}}] = \frac{2}{\pi} T (V_A + V_B) \, E\left(\frac{2\sqrt{V_A V_B}}{V_A + V_B}\right)$$

#### Notable special cases:
1. **Equal speeds ($V_A = V_B = V$):**
   Here $k = 1$. Since $E(1) = 1$:
   $$\mathbb{E}[D_{\text{rel}}] = \frac{4}{\pi} V T \approx 1.2732 \, V T$$
2. **Universal bounds:**
   For any flight paths with total path distances $D_A = V_A T$ and $D_B = V_B T$:
   $$|D_A - D_B| \le D_{\text{rel}} \le D_A + D_B$$

---

### Waypoint paths within a horizontal plane

Suppose Aircraft A flies along $M$ straight-line legs and Aircraft B flies along $N$ straight-line legs during the shared encounter duration $T$. The timeline decomposes into $K \le M + N - 1$ sub-intervals $[t_{k-1}, t_k]$ of duration $\Delta t_k = t_k - t_{k-1}$ ($\sum_{k=1}^K \Delta t_k = T$), in each of which both aircraft maintain constant velocities $\vec{v}_{A,k}$ and $\vec{v}_{B,k}$.

If each leg's horizontal heading is chosen independently from $\text{Uniform}[0, 2\pi)$ (uncorrelated with the other aircraft):
- In every sub-interval $k$, the relative heading $\theta_k = \theta_{A,k} - \theta_{B,k}$ is uniformly distributed on $[0, 2\pi)$.
- The expected relative speed in each interval depends only on the scalar speeds $V_{A,k}$ and $V_{B,k}$:
  $$\mathbb{E}[v_{\text{rel},k}] = \frac{2}{\pi} (V_{A,k} + V_{B,k}) E(k)$$

By **linearity of expectation**:

$$\mathbb{E}[D_{\text{rel}}] = \mathbb{E}\left[ \sum_{k=1}^K v_{\text{rel},k} \Delta t_k \right] = \sum_{k=1}^K \mathbb{E}[v_{\text{rel},k}] \Delta t_k$$

If the scalar speeds are constant throughout ($V_{A,k} = V_A$, $V_{B,k} = V_B$):

$$\mathbb{E}[D_{\text{rel}}] = \frac{2}{\pi} (V_A + V_B) E(k) \sum_{k=1}^K \Delta t_k = \frac{2}{\pi} T (V_A + V_B) E(k)$$

#### Application to circular loiter:
Consider an aircraft cruising in a straight line at speed $V_A$ and another aircraft loitering in a circular orbit of radius $R$ at speed $V_B$ (angular velocity $\omega = V_B / R$, period $\tau = 2\pi/\omega$). Over $N$ complete orbits ($T = N \tau$), the heading $\omega t$ sweeps through $[0, 2\pi)$ at a uniform rate. The time integral over each orbit evaluates identically to the uniform heading integral, yielding the exact same relative distance formula.

---

### Cruise with vertical oscillations

Suppose both aircraft cruise horizontally at constant speeds $V_A$ and $V_B$ with random independent headings $\theta_A, \theta_B \sim \text{Uniform}[0, 2\pi)$, while simultaneously undergoing vertical sinusoidal oscillations:

$$z_A(t) = \frac{H_A}{2} \cos(2\pi F_A t), \qquad z_B(t) = \frac{H_B}{2} \cos(2\pi F_B t + \phi_B)$$

where $H_A, H_B$ are the full peak-to-peak altitude ranges, $F_A, F_B$ are the oscillation frequencies, and $\phi_B$ is an arbitrary phase offset.

Differentiating with respect to time yields the vertical velocities:

$$v_{z,A}(t) = -\pi F_A H_A \sin(2\pi F_A t), \qquad v_{z,B}(t) = -\pi F_B H_B \sin(2\pi F_B t + \phi_B)$$

The vertical relative velocity is $v_{z,\text{rel}}(t) = v_{z,A}(t) - v_{z,B}(t)$. For distinct frequencies ($F_A \neq F_B$) or uncorrelated phases over $T \gg \frac{1}{|F_A - F_B|}$, the cross-term $\sin(2\pi F_A t)\sin(2\pi F_B t + \phi_B)$ averages to zero over time, so:

$$\overline{v_{z,\text{rel}}^2} = \overline{v_{z,A}^2} + \overline{v_{z,B}^2} = \frac{1}{2} \pi^2 F_A^2 H_A^2 + \frac{1}{2} \pi^2 F_B^2 H_B^2 = \frac{\pi^2}{2} \left( F_A^2 H_A^2 + F_B^2 H_B^2 \right)$$

The instantaneous 3D relative speed for a given relative horizontal angle $\theta$ is:

$$v_{\text{rel}}(\theta, t) = \sqrt{v_h^2(\theta) + v_{z,\text{rel}}^2(t)}$$

where $v_h(\theta) = \sqrt{V_A^2 + V_B^2 - 2 V_A V_B \cos\theta}$. Since vertical climb/descent rates are small compared to horizontal speeds ($v_{z,\text{rel}} \ll v_h$), we perform a Taylor series expansion:

$$\sqrt{v_h^2 + v_{z,\text{rel}}^2} = v_h \sqrt{1 + \frac{v_{z,\text{rel}}^2}{v_h^2}} \approx v_h + \frac{v_{z,\text{rel}}^2}{2 v_h}$$

Taking the time average over vertical oscillation periods:

$$\overline{v_{\text{rel}}}(\theta) \approx v_h(\theta) + \frac{\overline{v_{z,\text{rel}}^2}}{2 v_h(\theta)} = v_h(\theta) + \frac{\pi^2 \left(F_A^2 H_A^2 + F_B^2 H_B^2\right)}{4 \, v_h(\theta)}$$

Next, we integrate over the uniform horizontal heading $\theta \in [0, 2\pi)$:

$$\mathbb{E}[v_{\text{rel}}] \approx \mathbb{E}[v_h] + \frac{\pi^2 \left(F_A^2 H_A^2 + F_B^2 H_B^2\right)}{4} \mathbb{E}\left[\frac{1}{v_h}\right]$$

Evaluating the two integral expectations analytically:
1. **Mean horizontal speed:**
   $$\mathbb{E}[v_h] = \frac{1}{2\pi} \int_0^{2\pi} \sqrt{V_A^2 + V_B^2 - 2 V_A V_B \cos\theta} \, d\theta = \frac{2}{\pi}(V_A + V_B) E(k)$$
2. **Mean inverse horizontal speed:**
   $$\mathbb{E}\left[\frac{1}{v_h}\right] = \frac{1}{2\pi} \int_0^{2\pi} \frac{d\theta}{\sqrt{V_A^2 + V_B^2 - 2 V_A V_B \cos\theta}} = \frac{2}{\pi (V_A + V_B)} K(k)$$

where $k = \frac{2\sqrt{V_A V_B}}{V_A + V_B}$ and $K(k) = \int_0^{\pi/2} \frac{d\phi}{\sqrt{1 - k^2 \sin^2\phi}}$ is the complete elliptic integral of the first kind.

Substituting these into the expression and factoring out $\frac{2}{\pi}(V_A + V_B)$:

$$\mathbb{E}[v_{\text{rel}}] \approx \frac{2}{\pi}(V_A + V_B) \left[ E(k) + \frac{\pi^2 \left(F_A^2 H_A^2 + F_B^2 H_B^2\right)}{4 (V_A + V_B)^2} K(k) \right]$$

Multiplying by encounter duration $T$ gives the result:

$$\mathbb{E}[D_{\text{rel}}] \approx \frac{2}{\pi} T (V_A + V_B) \left[ E(k) + \frac{\pi^2 \left(F_A^2 H_A^2 + F_B^2 H_B^2\right)}{4 (V_A + V_B)^2} K(k) \right]$$

---

### Hover climb/descent + cruise

Suppose Aircraft $X$ ascends or descends in place (zero horizontal velocity, constant vertical velocity $v_{z,X} = \pm V_X$), while Aircraft $Y$ cruises horizontally at speed $V_Y$ with vertical sinusoidal oscillations:

$$z_Y(t) = \frac{H_Y}{2} \cos(2\pi F_Y t + \phi_Y)$$

The relative horizontal speed is constant at all times:

$$\|\vec{v}_{h,\text{rel}}\| = \|\vec{0} - \vec{v}_{h,Y}\| = V_Y$$

The vertical relative velocity is:

$$v_{z,\text{rel}}(t) = \pm V_X - v_{z,Y}(t) = \pm V_X + \hat{v}_{z,Y} \sin(2\pi F_Y t + \phi_Y)$$

where $\hat{v}_{z,Y} = \pi F_Y H_Y$ is the peak vertical speed of Aircraft $Y$.

The instantaneous 3D relative speed is:

$$v_{\text{rel}}(t) = \sqrt{V_Y^2 + \left(\pm V_X + \hat{v}_{z,Y}\sin(2\pi F_Y t + \phi_Y)\right)^2} = \sqrt{V_X^2 + V_Y^2 \pm 2 V_X \hat{v}_{z,Y}\sin(\dots) + \hat{v}_{z,Y}^2\sin^2(\dots)}$$

Let $V_0 = \sqrt{V_X^2 + V_Y^2}$ denote the unperturbed baseline speed. We factor $V_0$ out of the radical:

$$v_{\text{rel}}(t) = V_0 \sqrt{1 + x(t)}$$

where:

$$x(t) = \frac{\pm 2 V_X \hat{v}_{z,Y}\sin(2\pi F_Y t + \phi_Y) + \hat{v}_{z,Y}^2 \sin^2(2\pi F_Y t + \phi_Y)}{V_0^2}$$

Expanding $\sqrt{1 + x} \approx 1 + \frac{1}{2}x - \frac{1}{8}x^2$:
1. **Time average $\overline{x}$:**
   Since $\overline{\sin} = 0$ and $\overline{\sin^2} = \frac{1}{2}$:
   $$\overline{x} = \frac{\frac{1}{2}\hat{v}_{z,Y}^2}{V_0^2}$$
2. **Time average $\overline{x^2}$:**
   Keeping the dominant second-order term from squaring the linear part:
   $$\overline{x^2} \approx \frac{4 V_X^2 \hat{v}_{z,Y}^2 \overline{\sin^2}}{V_0^4} = \frac{2 V_X^2 \hat{v}_{z,Y}^2}{V_0^4}$$
3. **Combining averages:**
   $$\overline{\sqrt{1+x}} \approx 1 + \frac{1}{2}\overline{x} - \frac{1}{8}\overline{x^2} = 1 + \frac{\hat{v}_{z,Y}^2}{4 V_0^2} - \frac{V_X^2 \hat{v}_{z,Y}^2}{4 V_0^4} = 1 + \frac{\hat{v}_{z,Y}^2}{4 V_0^4}(V_0^2 - V_X^2)$$

Since $V_0^2 - V_X^2 = V_Y^2$ and $\hat{v}_{z,Y} = \pi F_Y H_Y$:

$$\overline{\sqrt{1+x}} \approx 1 + \frac{\pi^2 F_Y^2 H_Y^2 V_Y^2}{4 (V_X^2 + V_Y^2)^2}$$

Multiplying by $V_0 T = T \sqrt{V_X^2 + V_Y^2}$:

$$\mathbb{E}[D_{\text{rel}}] \approx T \sqrt{V_X^2 + V_Y^2} \left[ 1 + \frac{\pi^2 F_Y^2 H_Y^2 V_Y^2}{4 (V_X^2 + V_Y^2)^2} \right] = T \sqrt{V_X^2 + V_Y^2} + \frac{\pi^2 F_Y^2 H_Y^2 V_Y^2 T}{4 (V_X^2 + V_Y^2)^{3/2}}$$

---

### Hover climb/descent for both aircraft

Suppose both Aircraft A and Aircraft B are ascending or descending in place (zero horizontal velocity) with constant vertical velocities $V_A$ and $V_B$ (signed: positive for ascent, negative for descent):

$$\vec{v}_A = (0, 0, V_A), \qquad \vec{v}_B = (0, 0, V_B)$$

The instantaneous relative velocity vector is:

$$\vec{v}_{\text{rel}} = \vec{v}_A - \vec{v}_B = (0, 0, V_A - V_B)$$

The instantaneous relative speed is:

$$\|\vec{v}_{\text{rel}}\| = |V_A - V_B|$$

Integrating over duration $T$:

$$\mathbb{E}[D_{\text{rel}}] = \int_0^T |V_A - V_B| \, dt = T |V_A - V_B|$$

---

## Strategic mitigation

### Strategic mitigation fraction

#### Problem setup:
- A DFR flight operates during the time window $[0, T_A]$.
- Notice of the DFR flight is broadcast at time $t = -T_N$ ($T_N \ge 0$).
- Delivery flights originate at a Poisson rate $R_B$ up to time $-T_N$, after which **no new delivery flights launch** until the DFR flight completes at $t = T_A$.
- Any delivery flight already airborne at $-T_N$ continues to fly for its standard duration $T_B$.
- We assume $T_A \ge T_B - T_N$, which is satisfied in practice (e.g., DFR duration of 30–60 minutes vs. delivery clearance of $\le 6$ minutes).

#### Expected delivery flight hours overlapping with the DFR flight:
A delivery flight launched at launch time $t_s$ remains in the air during $[t_s, t_s + T_B]$.
- Delivery flights launched after $-T_N$ do not exist (ground stop).
- Delivery flights launched before $-T_B$ complete before $t = 0$ ($t_s + T_B < 0$).

**Case 1: Advance notice ($0 \le T_N < T_B$):**
Only flights launched in the window $t_s \in [-T_B, -T_N]$ remain airborne at or after $t = 0$. For each flight launched at $t_s \in [-T_B, -T_N]$, its overlap duration with the DFR mission $[0, T_A]$ is $(t_s + T_B)$.
Integrating over all launch times in $[-T_B, -T_N]$:
$$\mathbb{E}[\text{Overlap Time with Notice}] = \int_{-T_B}^{-T_N} R_B (t_s + T_B) \, dt_s = R_B \int_0^{T_B - T_N} u \, du = \frac{1}{2} R_B (T_B - T_N)^2$$

**Case 2: Complete advance notice ($T_N \ge T_B$):**
All airborne delivery flights have landed prior to $t = 0$, so:
$$\mathbb{E}[\text{Overlap Time with Notice}] = 0 \quad (\text{for } T_N \ge T_B)$$

**Case 3: Delayed notice ($T_N < 0$, notice given $|T_N|$ after DFR launch):**
Flights launched in $t_s \in [-T_B, 0]$ overlap with $[0, T_A]$ for duration $(t_s + T_B)$. Flights launched in $t_s \in [0, -T_N]$ originate during the DFR flight prior to notice and overlap for their full duration $T_B$.
$$\mathbb{E}[\text{Overlap Time with Notice}] = \int_{-T_B}^0 R_B (t_s + T_B) \, dt_s + \int_0^{-T_N} R_B T_B \, dt_s = \frac{1}{2} R_B T_B^2 + R_B T_B (-T_N) = \frac{1}{2} R_B T_B (T_B - 2 T_N)$$

#### Comparison against unmitigated baseline:
In the baseline scenario without strategic deconfliction (no ground stop, continuous delivery operations throughout the DFR flight), the expected number of delivery aircraft airborne at any instant is $R_B T_B$. The expected total delivery flight time during $[0, T_A]$ is:

$$\mathbb{E}[\text{Overlap Time Baseline}] = \int_0^{T_A} (R_B T_B) \, dt = R_B T_A T_B$$

#### Fraction of encounters strategically mitigated ($f_{\text{strategic}}$):
The fraction of encounters that remain unmitigated is the ratio of overlapping flight hours:

$$1 - f_{\text{strategic}} = \frac{\mathbb{E}[\text{Overlap Time with Notice}]}{\mathbb{E}[\text{Overlap Time Baseline}]}$$

Solving for the strategically mitigated fraction $f_{\text{strategic}}$:

$$f_{\text{strategic}} = \begin{cases} 1 - \dfrac{T_B - 2 T_N}{2 T_A}, & T_N < 0 \\ 1 - \dfrac{(T_B - T_N)^2}{2 T_A T_B}, & 0 \le T_N < T_B \\ 1, & T_N \ge T_B \end{cases}$$

---

## Flight phases

### Flight phase interaction weights

#### Problem setup and timelines

Let:
- A DFR flight operate over the mission time window $t \in [0, T_A]$, partitioned into $M$ sequential phases where phase $j \in \{1, \dots, M\}$ spans $[t_{A,j}^{\text{start}}, t_{A,j}^{\text{end}}]$ with duration $\Delta t_{A,j} = t_{A,j}^{\text{end}} - t_{A,j}^{\text{start}}$ (where $t_{A,0}^{\text{start}} = 0$ and $t_{A,M}^{\text{end}} = T_A$).
- Delivery flights originate at a Poisson rate $R_B$ uniformly over operational volume $V_{\text{ops}}$ up to notice time $-T_N$, after which no new delivery flights launch.
- Each delivery flight has duration $T_B$, partitioned into $N$ sequential phases where phase $i \in \{1, \dots, N\}$ spans internal flight age $\tau_B \in [t_{B,i}^{\text{start}}, t_{B,i}^{\text{end}}]$ with duration $\Delta t_{B,i} = t_{B,i}^{\text{end}} - t_{B,i}^{\text{start}}$ (where $t_{B,0}^{\text{start}} = 0$ and $t_{B,N}^{\text{end}} = T_B$).
- $T_A \ge T_B - T_N$ and $0 \le T_N < T_B$.

#### Active delivery population at DFR elapsed time $t$

A delivery flight launched at launch time $t_s \le -T_N$ has internal age $\tau_B = t - t_s$ at DFR mission time $t \ge 0$.

The flight remains airborne at time $t$ if and only if $t_s \le t \le t_s + T_B$, which requires:
$$t - T_B \le t_s \le -T_N \implies t + T_N \le \tau_B \le T_B$$

For $t > T_B - T_N$, this interval is empty and no delivery flights remain in the air.

The differential density of delivery aircraft with internal age in $[\tau_B, \tau_B + d\tau_B]$ per unit volume is:
$$d\lambda(\tau_B) = \frac{R_B}{V_{\text{ops}}} d\tau_B \qquad \text{for } \tau_B \in [t + T_N, T_B]$$

#### Differential collision rate and encounter area

At DFR time $t$, the DFR aircraft is in phase $j$ (kinematics $\vec{v}_{A,j}$). A delivery aircraft of age $\tau_B$ is in phase $i$ (kinematics $\vec{v}_{B,i}$).

The differential expected collision count per DFR flight contributed by regime $(i, j)$ over time element $dt$ and delivery age element $d\tau_B$ is:
$$d^2\mathbb{E}[N_{\text{coll}}^{(i,j)}] = \mathbb{E}[v_{\text{rel},ij}] A_{x,ij} \, d\lambda(\tau_B) \, dt = \frac{R_B}{V_{\text{ops}}} \mathbb{E}[v_{\text{rel},ij}] A_{x,ij} \, dt \, d\tau_B$$

Integrating over the active encounter domain in the $(t, \tau_B)$ plane:
$$\mathbb{E}[N_{\text{coll,DFR flight}}^{(i,j)}] = \frac{R_B}{V_{\text{ops}}} \mathbb{E}[v_{\text{rel},ij}] A_{x,ij} W_{ij}$$

where $W_{ij}$ is the geometric overlap area between the regime rectangle $R_{ij} = [t_{A,j}^{\text{start}}, t_{A,j}^{\text{end}}] \times [t_{B,i}^{\text{start}}, t_{B,i}^{\text{end}}]$ and the active airborne encounter region $\mathcal{T} = \{(t, \tau_B) : t \ge 0, \, \tau_B \le T_B, \, \tau_B - t \ge T_N\}$:
$$W_{ij} = \iint_{R_{ij}} \mathbf{1}_{\{\tau_B - t \ge T_N\}} \, dt \, d\tau_B$$

#### Total encounter area and connection to unmitigated density

Summing $W_{ij}$ over all $i \in \{1, \dots, N\}$ and $j \in \{1, \dots, M\}$ yields the total area of the active encounter triangle $\mathcal{T}$:
$$W_{\text{total}} = \sum_{i=1}^N \sum_{j=1}^M W_{ij} = \int_0^{T_B - T_N} \left( \int_{t + T_N}^{T_B} d\tau_B \right) dt = \int_0^{T_B - T_N} (T_B - T_N - t) \, dt = \frac{1}{2}(T_B - T_N)^2$$

Recalling the unmitigated delivery density $\lambda_{\text{unmitigated}} = \frac{R_B T_B}{V_{\text{ops}}} (1 - f_{\text{strategic}}) = \frac{R_B (T_B - T_N)^2}{2 V_{\text{ops}} T_A}$:
$$\frac{R_B}{V_{\text{ops}}} W_{\text{total}} = \frac{R_B (T_B - T_N)^2}{2 V_{\text{ops}}} = \lambda_{\text{unmitigated}} T_A$$

Defining the dimensionless normalized regime weight $w_{ij} = \frac{W_{ij}}{W_{\text{total}}} = \frac{W_{ij}}{\frac{1}{2}(T_B - T_N)^2}$ (where $\sum_{i,j} w_{ij} = 1$):
$$\mathbb{E}[N_{\text{coll,DFR flight}}] = \sum_{i=1}^N \sum_{j=1}^M \mathbb{E}[N_{\text{coll,DFR flight}}^{(i,j)}] = \sum_{i=1}^N \sum_{j=1}^M w_{ij} \left( \lambda_{\text{unmitigated}} T_A \mathbb{E}[v_{\text{rel},ij}] A_{x,ij} \right) = \sum_{i=1}^N \sum_{j=1}^M w_{ij} \, \mathbb{E}[N_{\text{coll,DFR flight}}^{(i,j)}]$$

Multiplying by annual DFR flight count $R_{A,\text{annual}}$ gives the total annual collision rate:
$$\mathbb{E}[N_{\text{collisions,annual}}] = \sum_{i=1}^N \sum_{j=1}^M w_{ij} \, \mathbb{E}[N_{\text{collisions,annual}}^{(i,j)}]$$

#### Closed-form evaluation of $W_{ij}$

For any rectangle $[a_1, a_2] \times [b_1, b_2]$, the double integral $\iint_{[a_1, a_2] \times [b_1, b_2]} \mathbf{1}_{\{\tau_B - t - T_N \ge 0\}} \, dt \, d\tau_B$ can be evaluated by applying the 2D Fundamental Theorem of Calculus with potential function $G(t, \tau_B) = -\frac{1}{2}\max(0, \tau_B - t - T_N)^2$, whose mixed second partial derivative is $\frac{\partial^2 G}{\partial t \partial \tau_B} = \mathbf{1}_{\{\tau_B - t - T_N \ge 0\}}$.

Letting $F(x) = \frac{1}{2}\max(0, x)^2$:
$$W_{ij} = F(b_2 - a_1 - T_N) - F(b_2 - a_2 - T_N) - F(b_1 - a_1 - T_N) + F(b_1 - a_2 - T_N)$$

where $a_1 = t_{A,j}^{\text{start}}$, $a_2 = t_{A,j}^{\text{end}}$, $b_1 = t_{B,i}^{\text{start}}$, and $b_2 = t_{B,i}^{\text{end}}$.

#### Key physical behaviors verified by the model

1. **DFR duration invariance:** For any DFR phase $j$ occurring after all delivery flights have cleared ($t_{A,j}^{\text{start}} \ge T_B - T_N$), we have $b_2 - a_1 - T_N \le T_B - (T_B - T_N) - T_N = 0$, so $W_{ij} = 0$. Hence, lengthening a DFR cruise mission beyond $T_B - T_N$ has zero effect on the collision rate per DFR flight or the relative weights of earlier phases.
2. **Delivery phase landing exposure:** When $T_N = 0$, the cumulative delivery exposure up to flight age $\tau$ is $\int_0^\tau s \, ds = \frac{1}{2}\tau^2$. The exposure density grows linearly with flight age $\tau$, meaning delivery flights near landing ($\tau \approx T_B$) experience far greater encounter weight than delivery flights near takeoff ($\tau \approx 0$).
3. **Preflight notice clearing early phases:** When $T_N > 0$, any delivery phase that finishes before notice time ($t_{B,i}^{\text{end}} \le T_N$) has $b_2 - a_1 - T_N \le T_N - 0 - T_N = 0$, yielding $W_{ij} = 0$. Such early phases (e.g. initial climb) are never encountered by the DFR flight.
