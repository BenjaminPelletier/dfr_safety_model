# DFR risk analysis via expanded bird-strike model

## Purpose

This repository contains a model intended to estimate collision risk/rate between homogenous high-volume delivery operations and periodic high-priority drone-as-first-responder (DFR) flights.  DFR flights provide notice to delivery flights a certain amount of time in advance of launch, and no delivery flights will launch after notice is given until the DFR flight completes.  However, any delivery flights already active will continue their operations, sometimes through DFR flight airspace.  This means that DFR flights may, at the beginning of the DFR flight, share airspace with active delivery flights that have not been strategically deconflicted.

## Bird strike model

The paper "ESTIMATING BIRD/AIRCRAFT COLLISION PROBABILITIES AND RISK UTILIZING SPATIAL POISSON PROCESSES" by Brady J. Vaira at the Air Force Institute of Technology describes a simple but powerful model for estimating collision risk.  Effectively, birds are treated as points in 3D space, an aircraft sweeps out a 3D volume composed of extruding its cross section along its flight trajectory, and there is a collision if a bird point is located within that swept volume.  The formula for expected number of collisions is simply $\mathbb{E}[N_{\text{collisions}}] = \lambda V$ where $\lambda$ is the density of birds (units of birds per volume) and $V$ is the size of the swept volume (units of volume).  With birds that are small and approximately stationary relative to the aircraft, $V = A D$ where $A$ is the cross-sectional area of the aircraft and $D$ is the distance traveled by the aircraft.

This model was used for parts of the ASTM F3548-21 safety case.

### Adjustment for two aircraft

To use this model for two aircraft, the approximations that the birds are small and stationary relative to the aircraft must be removed.  The "stationary birds" approximation can be removed by computing $D$ using the integral of relative velocity between the two aircraft; see [Model: relative velocity](#model-relative-velocity) below for more detail.  The "small birds" approximation can be removed by computing $A$ as the [Minkowski sum](https://en.wikipedia.org/wiki/Minkowski_addition) of the cross sections of both aircraft; see [Model: cross-sectional area via Minkowski sum](#model-cross-sectional-area-via-minkowski-sum) below for more detail.

## Absolute risk estimation

The flow chart below describes how an absolute risk (in units of expected collisions between a DFR drone and a delivery drone per year) can be estimated from information/assumptions about the characteristics of the two types of operations using the model summarized above.  See viewing note below.

```mermaid
flowchart
  subgraph DFRFlightCharacteristics ["DFR flight characteristics"]
    E2["Behavior (cruise, ascend/descend)"]
    E3["$$V_A, H_A, F_A$$"]
  end
  subgraph DeliveryFlightCharacteristics ["Delivery flight characteristics"]
    E7["Behavior (cruise, ascend/descend)"]
    E8["$$V_B, H_B, F_B$$"]
  end
  CrossSectionalAreaGraph["Cross-sectional area graph (see example below)"]
  SizeOfOpArea{{"Size of delivery operations area: $$V_{\text{ops}}$$"}}
  DeliveryRate{{"Rate of delivery flights: $$R_B$$"}}
  DeliveryFlightDuration{{"Delivery flight duration: $$T_B$$"}}
  DFRFlightDuration{{"DFR flight duration: $$T_A$$"}}
  DFRNotice{{"DFR preflight notice: $$T_N$$"}}

  CrossSectionalAreaEstimation["Estimate combined cross-sectional area based on type of operations, aircraft behavior, relative speeds, etc"]
  subgraph RelativeDistanceFormula ["Relative distance formula"]
    E4["Both cruise/loiter: $$\mathbb{E}[D_{\text{rel}}] \approx \frac{2}{\pi} T (V_A + V_B) \left[ E(k) + \frac{\pi^2 \left(F_A^2 H_A^2 + F_B^2 H_B^2\right)}{4 (V_A + V_B)^2} K(k) \right]$$"]
    E5["X ascend/descend + Y cruise/loiter: $$\mathbb{E}[D_{\text{rel}}] \approx T \sqrt{V_X^2 + V_Y^2} + \frac{\pi^2 F_Y^2 H_Y^2 V_Y^2 T}{4 (V_X^2 + V_Y^2)^{3/2}}$$"]
    E14["Both ascend/descend: $$\mathbb{E}[D_{\text{rel}}] = T \left|{V_A - V_B}\right|$$"]
  end
  subgraph DeliveryDensityFormula ["Delivery flights density formula"]
    E9["$$\lambda_{\text{all deliveries}} = \frac{R_B T_B} {V_{\text{ops}}}$$"]
  end
  subgraph StrategicMitigationFractionFormula ["Strategic mitigation fraction formula"]
    E12["$$f_{\text{strategic}} = 1; T_N \ge T_B$$"]
    E11["$$f_{\text{strategic}} = 1 - \dfrac{{\left(T_B - T_N\right)}^2} {2 T_A T_B}; 0 \le T_N \lt T_B$$"]
    E15["$$f_{\text{strategic}} = 1 - \dfrac{T_B - 2 T_N} {2 T_A}; T_N \lt 0$$"]
  end

  RelativeDistance{{"Relative distance during DFR flight: $$D_{\text{rel,DFR}}$$"}}
  CrossSectionalArea{{"Collision-based combined cross-sectional area: $$A_x$$"}}
  DeliveryDensity{{"Delivery flight density: $$\lambda_{\text{all deliveries}}$$"}}
  StrategicMitigationFraction{{"Fraction of delivery flights separated strategically: $$f_{\text{strategic}}$$"}}

  subgraph VolumeFormula ["Swept volume formula"]
    E6["$$V_{\text{swept}} = D A_x$$"]
  end
  subgraph StrategicMitigationFormula ["Strategic mitigation formula"]
    E10["$$\lambda_{\text{unmitigated}} = \lambda_{\text{all deliveries}} (1 - f_{\text{strategic}})$$"]
  end

  SweptVolume{{"Swept volume for DFR flight: $$V_{\text{swept,DFR}}$$"}}
  BirdDensity{{"Density of delivery flights encountered by DFR flight: $$\lambda_{\text{unmitigated}}$$"}}

  subgraph BirdStrikeModel ["Bird strike model"]
    E1["$$\mathbb{E}[N_{\text{collisions}}] = \lambda V_\text{swept}$$"]
  end

  CollisionRatePerDFRFlight{{"Collision rate per DFR flight: $$\mathbb{E}[N_{\text{collisions,DFR flight}}]$$"}}
  DFRAnnualFlightQuantity{{"Rate of DFR flights: $$R_A$$"}}

  subgraph AnnualRiskFormula ["Annual risk formula"]
    E13["$$\mathbb{E}[N_{\text{collisions,annual}}] = \mathbb{E}[N_{\text{collisions,DFR flight}}] R_{A,\text{annual}}$$"]
  end

  AnnualRisk{{"Annual risk: $$\mathbb{E}[N_{\text{collisions,annual}}]$$"}}

  DFRFlightCharacteristics --> RelativeDistanceFormula --> RelativeDistance --> VolumeFormula --> SweptVolume --> BirdStrikeModel --> CollisionRatePerDFRFlight --> AnnualRiskFormula --> AnnualRisk
  DFRFlightDuration --> RelativeDistanceFormula
  DeliveryFlightCharacteristics --> RelativeDistanceFormula
  DFRFlightCharacteristics -.-> CrossSectionalAreaEstimation --> CrossSectionalArea --> VolumeFormula
  CrossSectionalAreaGraph --> CrossSectionalAreaEstimation
  SizeOfOpArea --> DeliveryDensityFormula --> DeliveryDensity --> StrategicMitigationFormula --> BirdDensity --> BirdStrikeModel
  DeliveryFlightDuration --> DeliveryDensityFormula
  DeliveryRate --> DeliveryDensityFormula
  StrategicMitigationFraction --> StrategicMitigationFormula
  DeliveryFlightDuration --> StrategicMitigationFractionFormula --> StrategicMitigationFraction
  DFRFlightDuration --> StrategicMitigationFractionFormula
  DFRNotice --> StrategicMitigationFractionFormula
  DFRAnnualFlightQuantity --> AnnualRiskFormula
```
_Viewing note: GitHub [does not render math properly in Mermaid diagrams](https://github.com/orgs/community/discussions/149217).  The above flowchart can be viewed much more effectively by clicking the copy icon in the upper right corner, then pasting the content into [mermaid.live](https://mermaid.live)._

### Input parameters

<table>
  <thead>
    <tr>
      <th>Applicability</th>
      <th>Category</th>
      <th>Parameter</th>
      <th>Description</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td rowspan="6">Universal</td>
      <td rowspan="3">DFR operations</td>
      <td><i>T<sub>N</sub></i></td>
      <td>Duration of notice given before a DFR flight launches (e.g., 2 minutes; negative if notice is given after launch)</td>
    </tr>
    <tr>
      <td><i>T</i><sub>A</sub></td>
      <td>Duration of a DFR flight (e.g., 60 minutes)</td>
    </tr>
    <tr>
      <td><i>R</i><sub>A</sub></td>
      <td>Rate at which DFR flights operate (e.g., 500 flights/year, 1.37 flights/day)</td>
    </tr>
    <tr>
      <td rowspan="3">Delivery operations</td>
      <td><i>T</i><sub>B</sub></td>
      <td>Duration of a delivery flight (e.g., 6 minutes)</td>
    </tr>
    <tr>
      <td><i>V</i><sub>ops</sub></td>
      <td>Effective size of delivery drones' operational volume (e.g., &pi;(5 km)<sup>2</sup>(350 ft) = 8.4&times;10<sup>9</sup> m<sup>3</sup>)</td>
    </tr>
    <tr>
      <td><i>R</i><sub>B</sub></td>
      <td>Rate at which delivery flights originate during the times DFR flights may operate (e.g., 100 flights/hour)</td>
    </tr>
    <tr>
      <td rowspan="7">Per flight segment</td>
      <td rowspan="3">DFR flight behavior</td>
      <td><i>V</i><sub>A</sub></td>
      <td>Speed at which the DFR aircraft moves (e.g., 35 mph in cruise/moving loiter, 3 m/s in ascent/descent).  Negative if descending in place.</td>
    </tr>
    <tr>
      <td><i>H</i><sub>A</sub></td>
      <td>Size of altitude range in which DFR aircraft cruises/loiters when moving (e.g., 300 ft; N/A for ascent/descent)</td>
    </tr>
    <tr>
      <td><i>F</i><sub>A</sub></td>
      <td>Frequency at which DFR aircraft traverses its full altitude range during cruise/moving-loiter (e.g., once every 5 minutes; N/A for ascent/descent)</td>
    </tr>
    <tr>
      <td rowspan="3">Delivery flight behavior</td>
      <td><i>V</i><sub>B</sub></td>
      <td>Speed at which the delivery aircraft moves (e.g., 60 mph).  Negative if descending in place.</td>
    </tr>
    <tr>
      <td><i>H</i><sub>B</sub></td>
      <td>Size of altitude range in which the delivery aircraft cruises/loiters when moving (e.g., 100 ft; N/A for ascent/descent)</td>
    </tr>
    <tr>
      <td><i>F</i><sub>B</sub></td>
      <td>Frequency at which delivery aircraft traverses its full altitude range during cruise/moving-loiter (e.g., once every 3 minutes; N/A for ascent/descent)</td>
    </tr>
    <tr>
      <td>Delivery-DFR interactions</td>
      <td><i>A<sub>x</sub></i></td>
      <td>Combined/effective cross-sectional area for computing collisions; see <a href="#model-cross-sectional-area-via-minkowski-sum">Cross-sectional area via Minkowski sum</a>, estimate using a graph similar to the one in that section appropriate to the pair of aircraft, identifying an elevation angle appropriate to the interactions relevant to the flight behaviors. (e.g., 1.0 m<sup>2</sup>)</td>
    </tr>
  </tbody>
</table>

### Flight phases

In practice, operational flights are not restricted to a single monolithic behavior; instead, missions are partitioned into sequential flight phases (e.g., vertical takeoff/climb, horizontal cruise or loiter, and vertical descent/landing).

Because delivery launches stop upon DFR notice ($T_N$), delivery flights only share airspace with the DFR flight during the beginning of the DFR mission ($t \in [0, T_B - T_N]$). Consequently:
- **DFR phase exposure:** Any DFR flight phase occurring after $t = T_B - T_N$ has zero encounters with delivery drones. Extending DFR mission length (e.g., a 10x longer cruise) does not increase exposure or dilute the weighting of earlier phases.
- **Delivery phase exposure:** Delivery aircraft active during the DFR flight are nearing the end of their flights (elapsed mission time $\tau_B \ge t + T_N \ge T_N$), so the encounter is disproportionately exposed to later delivery phases (descent/landing) and sees fewer (or zero) delivery aircraft in earlier phases (climb/takeoff).

#### Interaction regime weights

To evaluate risk across $N$ sequential delivery phases and $M$ sequential DFR phases:

1. **Phase timelines:**
   - Delivery phase $i \in \{1, \dots, N\}$ spans delivery mission time interval $[t_{B,i}^{\text{start}}, t_{B,i}^{\text{end}}]$ with duration $\Delta t_{B,i} = t_{B,i}^{\text{end}} - t_{B,i}^{\text{start}}$.
   - DFR phase $j \in \{1, \dots, M\}$ spans DFR mission time interval $[t_{A,j}^{\text{start}}, t_{A,j}^{\text{end}}]$ with duration $\Delta t_{A,j} = t_{A,j}^{\text{end}} - t_{A,j}^{\text{start}}$.

2. **Geometric overlap in the $(t, \tau_B)$ timeline plane:**
   Regime $(i, j)$ defines a rectangle $R_{ij} = [t_{A,j}^{\text{start}}, t_{A,j}^{\text{end}}] \times [t_{B,i}^{\text{start}}, t_{B,i}^{\text{end}}]$. Active airborne encounters only occur in the region $\tau_B - t \ge T_N$ (with $t \ge 0, \tau_B \le T_B$). The unmitigated encounter weight $W_{ij}$ (units of $\text{s}^2$) is the area of overlap between $R_{ij}$ and this active encounter triangle:
   $$W_{ij} = \iint_{R_{ij}} \mathbf{1}_{\{\tau_B - t \ge T_N\}} \, dt \, d\tau_B$$
   Defining $F(x) = \frac{1}{2}\max(0, x)^2$, $W_{ij}$ evaluates directly in closed form:
   $$W_{ij} = F(t_{B,i}^{\text{end}} - t_{A,j}^{\text{start}} - T_N) - F(t_{B,i}^{\text{end}} - t_{A,j}^{\text{end}} - T_N) - F(t_{B,i}^{\text{start}} - t_{A,j}^{\text{start}} - T_N) + F(t_{B,i}^{\text{start}} - t_{A,j}^{\text{end}} - T_N)$$

3. **Normalized regime weights:**
   The total active overlap area is $W_{\text{total}} = \sum_{i=1}^N \sum_{j=1}^M W_{ij} = \frac{1}{2}(T_B - T_N)^2$ (for $0 \le T_N < T_B$, and $0$ for $T_N \ge T_B$). The normalized weight for regime $(i, j)$ is:
   $$w_{ij} = \frac{W_{ij}}{W_{\text{total}}} = \frac{W_{ij}}{\frac{1}{2}(T_B - T_N)^2}, \qquad \sum_{i=1}^N \sum_{j=1}^M w_{ij} = 1$$
   [See derivation.](./derivations.md#flight-phase-interaction-weights)

4. **Weighted overall collision rate:**
   The total annual collision rate is the weighted sum across all regimes:
   $$\mathbb{E}[N_{\text{collisions,annual}}] = \sum_{i=1}^N \sum_{j=1}^M w_{ij} \, \mathbb{E}[N_{\text{collisions,annual}}^{(i,j)}]$$
   where each $\mathbb{E}[N_{\text{collisions,annual}}^{(i,j)}]$ is computed using regime $(i, j)$ kinematics and combined cross-sectional area $A_{x,ij}$.

#### Example: Segmented delivery flight vs. cruising DFR flight

Suppose a delivery flight lasts $T_B = 6\text{ minutes}$ ($360\text{ s}$) with three phases:
- **Phase 1 (Climb in place):** $[0\text{ s}, 25.4\text{ s}]$ (ascends $250\text{ ft}$ at $3\text{ m/s}$)
- **Phase 2 (Cruise):** $[25.4\text{ s}, 321.9\text{ s}]$ ($60\text{ mph}$, $H_B = 100\text{ ft}$, $F_B = 2 / 6\text{ min}$)
- **Phase 3 (Descent in place):** $[321.9\text{ s}, 360.0\text{ s}]$ (descends $250\text{ ft}$ at $2\text{ m/s}$)

and the DFR aircraft cruises throughout its flight ($T_A = 60\text{ min}$, $M = 1$):

- **With 2 minutes notice ($T_N = 120\text{ s}$):**
  $W_{\text{total}} = \frac{1}{2}(360 - 120)^2 = 28{,}800\text{ s}^2$.
  - **Regime (1, 1) — Delivery Climb + DFR Cruise:** $w_{1,1} = 0.0\%$ (all airborne delivery drones have already passed climb before DFR launch).
  - **Regime (2, 1) — Delivery Cruise + DFR Cruise:** $w_{2,1} \approx 70.8\%$.
  - **Regime (3, 1) — Delivery Descent + DFR Cruise:** $w_{3,1} \approx 29.2\%$.

- **With no notice ($T_N = 0\text{ s}$):**
  $W_{\text{total}} = \frac{1}{2}(360)^2 = 64{,}800\text{ s}^2$.
  - **Regime (1, 1) — Delivery Climb + DFR Cruise:** $w_{1,1} = \frac{\frac{1}{2}(25.4)^2}{64{,}800} \approx 0.50\%$ (down from $7.0\%$ under duration-only weighting).
  - **Regime (2, 1) — Delivery Cruise + DFR Cruise:** $w_{2,1} \approx 79.5\%$.
  - **Regime (3, 1) — Delivery Descent + DFR Cruise:** $w_{3,1} = \frac{\frac{1}{2}(360^2 - 321.9^2)}{64{,}800} \approx 20.05\%$ (nearly double its $10.6\%$ time fraction).

## Model: relative velocity

With both aircraft moving, the extrusion path of the swept volume is the relative velocity of the two aircraft (the difference between velocities) integrated over flight time.  While this depends heavily on the specifics of any individual pair of flights, it is useful to consider classes of behaviors.

### Cruise within a horizontal plane

If each aircraft is traveling in a random direction horizontally but not changing elevation, the expected value of total relative distance (integral of relative velocity) is:

$$\mathbb{E}[D_{\text{rel}}] = \frac{2}{\pi} T (V_A + V_B) \, E(k)$$

where $k = \frac{2\sqrt{V_A V_B}}{V_A + V_B}$, $V_A$ is the speed of aircraft A, $V_B$ is the speed of aircraft B, $T$ is the duration of the encounter, and $E(k) = \int_0^{\pi/2} \sqrt{1 - k^2 \sin^2\phi} \, d\phi$ is the complete elliptic integral of the second kind.  [See derivation.](./derivations.md#cruise-within-a-horizontal-plane)

### Waypoint paths within a horizontal plane

The formula for expected relative distance above remains valid if the time is divided into multiple sections.  As long as the directions of travel remain uncorrelated with each other (aircraft A's movement is not synchronized with aircraft B's movement), then each aircraft can change directions any number of times during the flight and the above formula remains true.  So, for instance, a circular loiter follows the above formula as long as the other aircraft's movement is not synchronized to the loiter circle.  [See derivation.](./derivations.md#waypoint-paths-within-a-horizontal-plane)

### Cruise with vertical oscillations

To incorporate inevitable changes in altitude, we can improve the model above by supposing both aircraft fly as above, but also undergo vertical oscillation:

$$z_A(t) = \frac{H_A}{2} \cos(2\pi F_A t), \qquad z_B(t) = \frac{H_B}{2} \cos(2\pi F_B t + \phi_B)$$

In this case, the expected value of total relative distance can be approximated (when $V_A \neq V_B$) as:

$$\mathbb{E}[D_{\text{rel}}] \approx \frac{2}{\pi} T (V_A + V_B) \left[ E(k) + \frac{\pi^2 \left(F_A^2 H_A^2 + F_B^2 H_B^2\right)}{4 (V_A + V_B)^2} K(k) \right]$$

where $k = \frac{2\sqrt{V_A V_B}}{V_A + V_B}$, $E(k)$ is the complete elliptic integral of the second kind, and $K(k) = \int_0^{\pi/2} \frac{d\phi}{\sqrt{1 - k^2 \sin^2\phi}}$ is the complete elliptic integral of the first kind.  [See derivation.](./derivations.md#cruise-with-vertical-oscillations)

### Hover climb/descent + cruise

If one aircraft ($X$) ascends or descends in place at speed $V_X$ while the other aircraft ($Y$) behaves as above (cruise at horizontal speed $V_Y$ with vertical oscillations $H_Y, F_Y$), the expected value of total relative distance can be approximated as:

$$\mathbb{E}[D_{\text{rel}}] \approx T \sqrt{V_X^2 + V_Y^2} + \frac{\pi^2 F_Y^2 H_Y^2 V_Y^2 T}{4 (V_X^2 + V_Y^2)^{3/2}}$$

[See derivation.](./derivations.md#hover-climbdescent--cruise)

### Hover climb/descent for both aircraft

If both aircraft ascend or descend in place:

$$\mathbb{E}[D_{\text{rel}}] = T \left| V_A - V_B \right|$$

where $V_A$ and $V_B$ are vertical velocities (positive for ascent, negative for descent).  [See derivation.](./derivations.md#hover-climbdescent-for-both-aircraft)

## Model: cross-sectional area via Minkowski sum

In the traditional bird strike model, cross-sectional area is relatively easy to estimate: simply add up the silhouette area of the aircraft in the direction of travel.  For instance:

![Simple cross-section example](./assets/simple_cross_section.png)

With two aircraft, a single combined cross-sectional area can be computed from the combination of the cross-sectional area of each aircraft via Minkowski addition (like convolving one cross section with the other).  For instance, if the aircraft are approaching head on, the combined cross-sectional area might look like this:

![Minkowski sum head-on](./assets/minkowski_sum1.png)<br>
_Sum image generated with [add_minkowski.py](./cross_sections/add_minkowski.py)._

The cross-section of each aircraft depends on the direction of the relative velocity of the other aircraft.  For instance, if the quadcopter were moving left (rather than forward) while also climbing when it impacted the VTOL aircraft flying forward in straight-and-level cruise, the cross-sectional profiles might look like this:

![Minkowski sum max](./assets/minkowski_sum2.png)

If both aircraft were descending/ascending in place, the cross-sectional profiles might look like this (*this is the worst-case combined cross-sectional area in the dataset*):

![Minkowski sum ascending/descending](./assets/minkowski_sum3.png)

Like relative velocity, the specific time-varying function of cross-sectional area for a pair of flights depends strongly on the specifics of the flights.  Unfortunately, the weighting of different cross-section combinations varies with the relative speeds of the aircraft as well as operational scenario, so it is difficult to compute a generally-applicable value.  Fortunately, the range of reasonable values for this cross-sectional area is somewhat limited, especially when the operational profile and relative speeds can be estimated.

The graph below shows the range of values for combined cross-sectional area as a function of the elevation angle of the two aircraft's relative velocity.  An elevation angle of 0 occurs when the aircraft are both operating at constant altitudes.  Elevation angles near 0 occur when one or both aircraft's horizontal speed is substantially greater than either aircraft's vertical speed.  Elevation angles near 90 occur when the vertical speed of one or both aircraft is substantially greater than either aircraft's horizontal speed.

![Combined cross-sectional area versus relative elevation angle](./assets/combined_area_x10_hummingbird.png)<br>
_Generated with [plot_elevation.py](./cross_sections/plot_elevation.py)._

## Model: mitigation via strategic coordination

When a DFR flight provides notice $T_N$ prior to launch, all future delivery flight launches are halted until the DFR flight completes (duration $T_A$). However, delivery flights already airborne at the time notice is received continue their flights normally (each lasting duration $T_B$).

With a negative notice time ($T_N < 0$), notice is given $|T_N|$ after the DFR flight launches. There is zero mitigation from strategic coordination for the first $|T_N|$ of the DFR flight, after which no new delivery flights launch.

To account for this operational rule, the model computes the fraction of delivery encounters strategically mitigated, $f_{\text{strategic}}$, by comparing the total delivery flight time overlapping with the DFR flight against the uninterrupted baseline (continuous delivery operations without a ground stop):

$$f_{\text{strategic}} = \frac{H(T_A + T_N) - H(T_N)}{T_A T_B}$$

where

$$H(u) = \int_0^u \min(T_B, \max(0, s)) \, ds = \begin{cases} 0, & u \le 0 \\ \frac{1}{2} u^2, & 0 < u < T_B \\ T_B u - \frac{1}{2} T_B^2, & u \ge T_B \end{cases}$$

When all airborne delivery flights clear before the DFR mission ends ($T_A + T_N \ge T_B$), this evaluates directly to:

$$f_{\text{strategic}} = \begin{cases} 1 - \dfrac{T_B - 2 T_N}{2 T_A}, & T_N < 0 \\ 1 - \dfrac{(T_B - T_N)^2}{2 T_A T_B}, & 0 \le T_N < T_B \\ 1, & T_N \ge T_B \end{cases}$$

If the DFR flight completes before pre-notice delivery traffic fully clears ($T_N \le 0$ and $0 < T_A + T_N < T_B$), partial mitigation during the remaining flight window evaluates to $f_{\text{strategic}} = \frac{(T_A + T_N)^2}{2 T_A T_B}$.

The unmitigated delivery drone density encountered by the DFR flight is then:

$$\lambda_{\text{unmitigated}} = \lambda_{\text{all deliveries}} (1 - f_{\text{strategic}})$$

If the notice duration equals or exceeds the delivery flight duration ($T_N \ge T_B$), all airborne delivery flights will have completed and landed before the DFR aircraft launches, achieving complete strategic separation ($f_{\text{strategic}} = 1$, $\lambda_{\text{unmitigated}} = 0$).  [See derivation.](./derivations.md#strategic-mitigation-fraction)
