# DFR risk analysis via expanded bird-strike model

## Purpose

This repository contains a model intended to estimate collision risk/rate between homogenous high-volume delivery operations and periodic high-priority drone-as-first-responder (DFR) flights.  DFR flights provide notice to delivery flights a certain amount of time in advance of launch, and no delivery flights will launch after notice is given until the DFR flight completes.  However, any delivery flights already active will continue their operations without adjustment due to the notice.  This means that DFR flights may, at the beginning of the DFR flight, share airspace with active delivery flights that have not been strategically deconflicted.

## Bird strike model

The paper "ESTIMATING BIRD/AIRCRAFT COLLISION PROBABILITIES AND RISK UTILIZING SPATIAL POISSON PROCESSES" by Brady J. Vaira at the Air Force Institute of Technology describes a simple but powerful model for estimating collision risk.  Effectively, birds are treated as points in 3D space, an aircraft sweeps out a 3D volume composed of extruding its cross section along its flight trajectory, and there is a collision if a bird point is located within that swept volume.  The formula for expected number of collisions is simply $\mathbb{E}[N_{\text{collisions}}] = \lambda V$ where $\lambda$ is the density of birds (units of birds per volume) and $V$ is the size of the swept volume (units of volume).  With birds that are small and approximately stationary relative to the aircraft, $V = A D$ where $A$ is the cross-sectional area of the aircraft and $D$ is the distance traveled by the aircraft.

This model was used for parts of the ASTM F3548-21 safety case.

### Adjustment for two aircraft

To use this model for two aircraft, the approximations that the birds are small and stationary relative to the aircraft must be removed.  The "stationary birds" approximation can be removed by computing $D$ using the integral of relative velocity between the two aircraft; see [Model: relative velocity](#model-relative-velocity) below for more detail.  The "small birds" approximation can be removed by computing $A$ as the [Minkowski sum](https://en.wikipedia.org/wiki/Minkowski_addition) of the cross sections of both aircraft; see [Model: cross-sectional area via Minkowski sum](#model-cross-sectional-area-via-minkowski-sum) below for more detail.

## Absolute risk estimation

The flow chart below describes how an absolute risk (in units of expected collisions between a DFR drone and a delivery drone per year) can be estimated from information/assumptions about the characteristics of the two types of operations using the model summarized above.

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
  DFRAnnualFlightQuantity{{"Number of DFR flights per year: $$N_{\text{annual DFR flights}}$$"}}

  subgraph AnnualRiskFormula ["Annual risk formula"]
    E13["$$\mathbb{E}[N_{\text{collisions,annual}}] = \mathbb{E}[N_{\text{collisions,DFR flight}}] N_{\text{annual DFR flights}}$$"]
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
      <td>Duration of notice given before a DFR flight launches (e.g., 2 minutes)</td>
    </tr>
    <tr>
      <td><i>T</i><sub>A</sub></td>
      <td>Duration of a DFR flight (e.g., 60 minutes)</td>
    </tr>
    <tr>
      <td><i>N</i><sub>annual DFR flights</sub></td>
      <td>Number of DFR flights per year (e.g., 500 flights/year)</td>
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

In practice, operational flights are not restricted to a single monolithic behavior; instead, missions are partitioned into multiple distinct flight phases (e.g., vertical takeoff/climb, horizontal transit or loiter, and vertical descent/landing).

The pipeline shown above evaluates risk under a single assumed pair of flight behaviors. To estimate the overall collision rate for complete operations, we can define $N$ phases for delivery flights and $M$ phases for DFR flights:

1. **Phase time fractions:**
   - For delivery flights, phase $i \in \{1, \dots, N\}$ has duration $t_{B,i}$, representing a time fraction $w_{B,i} = \frac{t_{B,i}}{T_B}$, where $\sum_{i=1}^N w_{B,i} = 1$.
   - For DFR flights, phase $j \in \{1, \dots, M\}$ has duration $t_{A,j}$, representing a time fraction $w_{A,j} = \frac{t_{A,j}}{T_A}$, where $\sum_{j=1}^M w_{A,j} = 1$.

2. **Joint regime probabilities:**
   The simultaneous occurrence of delivery phase $i$ and DFR phase $j$ defines an interaction regime $(i, j)$ with weight:
   $$w_{ij} = w_{B,i} \cdot w_{A,j}, \qquad \sum_{i=1}^N \sum_{j=1}^M w_{ij} = 1$$

3. **Regime-specific parameters:**
   For each interaction regime $(i, j)$, the user evaluates the corresponding relative distance formula and selects the appropriate combined cross-sectional area $A_{x,ij}$ from an $N \times M$ matrix (since $A_x$ depends on the relative kinematics of both aircraft during that specific regime).

4. **Weighted overall collision rate:**
   The total annual collision rate is the probability-weighted sum of the collision rates across all $N \times M$ regimes:
   $$\mathbb{E}[N_{\text{collisions,annual}}] = \sum_{i=1}^N \sum_{j=1}^M w_{ij} \, \mathbb{E}[N_{\text{collisions,annual}}^{(i,j)}]$$

#### Example: Segmented delivery flight vs. cruising DFR flight

Suppose a delivery flight lasts $T_B = 6\text{ minutes}$ ($360\text{ s}$) with three phases:
- **Phase 1 (Climb in place):** Ascends $250\text{ ft}$ ($76.2\text{ m}$) at $3\text{ m/s}$. Duration $= 25.4\text{ s} \implies w_{B,1} \approx 7.0\%$.
- **Phase 2 (Cruise):** Cruises at $60\text{ mph}$ with $H_B = 100\text{ ft}$ and $F_B = 2 / (6\text{ min})$ for $296.5\text{ s} \implies w_{B,2} \approx 82.4\%$.
- **Phase 3 (Descent in place):** Descends $250\text{ ft}$ ($76.2\text{ m}$) at $2\text{ m/s}$. Duration $= 38.1\text{ s} \implies w_{B,3} \approx 10.6\%$.

If the DFR aircraft is assumed to cruise/loiter throughout its flight ($M = 1$, $w_{A,1} = 1.0$), there are $3 \times 1 = 3$ interaction regimes:
- **Regime (1, 1):** Delivery climbing in place ($3\text{ m/s}$) + DFR cruising ($w_{1,1} \approx 0.070$)
- **Regime (2, 1):** Delivery cruising ($60\text{ mph}$) + DFR cruising ($w_{2,1} \approx 0.824$)
- **Regime (3, 1):** Delivery descending in place ($2\text{ m/s}$) + DFR cruising ($w_{3,1} \approx 0.106$)

The model calculates the collision rate for each regime using its respective kinematics and $A_x$, then sums them weighted by $w_{ij}$.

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

To account for this operational rule, the model computes the fraction of delivery encounters strategically mitigated, $f_{\text{strategic}}$, by comparing the total delivery flight time overlapping with the DFR flight against the uninterrupted baseline (continuous delivery operations without a ground stop):

$$f_{\text{strategic}} = \begin{cases} 1 - \dfrac{(T_B - T_N)^2}{2 T_A T_B}, & 0 \le T_N < T_B \\ 1, & T_N \ge T_B \end{cases}$$

The unmitigated delivery drone density encountered by the DFR flight is then:

$$\lambda_{\text{unmitigated}} = \lambda_{\text{all deliveries}} (1 - f_{\text{strategic}})$$

If the notice duration equals or exceeds the delivery flight duration ($T_N \ge T_B$), all airborne delivery flights will have completed and landed before the DFR aircraft launches, achieving complete strategic separation ($f_{\text{strategic}} = 1$, $\lambda_{\text{unmitigated}} = 0$).  [See derivation.](./derivations.md#strategic-mitigation-fraction)
