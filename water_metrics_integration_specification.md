# Feature Integration Specification: Data Center Water Consumption & Savings Metrics

## 1. Objective & Architectural Guardrails

### Goal
Extend the existing Golden-Path Carbon-Aware CI/CD Platform to calculate, enforce (via SLOs), and report **Water Consumption ($W_{\text{total}}$)** and **Water Savings ($\Delta W_{\text{total}}$)** alongside existing **Carbon ($\text{CO}_2\text{e}$)** and **DORA metrics**.

### Critical Guardrails for AI Coding Assistant
1. **Non-Destructive Additive Integration:** Do **NOT** alter, rename, or remove existing carbon calculation schemas, DORA metric collectors, CI/CD runner dispatch APIs, or SLO evaluation logic. All water metrics must be implemented as **additive fields** and **parallel/composable functions**.
2. **Graceful Degradation (Fallback Safety):** If water intensity data (`EWIF` or `WUE_site`) is unavailable from external APIs or missing for a region, the system must fall back to deterministic regional defaults (defined in Section 4) and log a warning—**never block or fail a CI/CD pipeline execution** due to missing water telemetry.
3. **Backward Compatibility:** Existing API payloads, database tables, and dashboard exports (JSON/Prometheus/Grafana) must retain all existing keys while appending new `water_*` fields.
4. **Unit Consistency:** All internal calculations must strictly use:
   * Energy: **Kilowatt-hours ($\text{kWh}$)**
   * Water Volume: **Liters ($\text{L}$)**
   * Water Intensity Factors (`WUE_site`, `EWIF`): **Liters per Kilowatt-hour ($\text{L/kWh}$)**
   * Carbon Intensity: **Grams $\text{CO}_2\text{eq}$ per Kilowatt-hour ($\text{gCO}_2\text{eq/kWh}$)**

---

## 2. Mathematical Model & Formulas

Implement a pure, deterministic calculation module (e.g., `water_calculator.py` / `waterCalculator.ts` / `water_metrics.go` matching the existing codebase language).

### 2.1 Core Definitions
* $E_{\text{IT}}$: IT workload energy consumed by the CI/CD job ($\text{kWh}$).
* $\text{PUE}$: Power Usage Effectiveness of the target cloud region (dimensionless, $\ge 1.0$).
* $E_{\text{total}}$: Total facility energy attributed to the job ($\text{kWh}$), where:
  $$E_{\text{total}} = E_{\text{IT}} \times \text{PUE}$$
  *(Note: If the existing system only measures $E_{\text{total}}$, derive $E_{\text{IT}} = \frac{E_{\text{total}}}{\text{PUE}}$.)*
* $\text{WUE}_{\text{site}}$: On-site Water Usage Effectiveness for data center cooling/humidification ($\text{L/kWh}$ of IT energy).
* $\text{EWIF}$: Energy Water Intensity Factor of the regional electricity grid ($\text{L/kWh}$ of generated electricity).
* $\text{WSF}$: Optional Water Scarcity Factor (dimensionless stress index, default $0.0$ if disabled).

### 2.2 Per-Run Water Footprint Calculation
For any single CI/CD pipeline execution in region $r$ at timestamp $t$:

1. **Scope 1 — Direct On-Site Cooling Water ($W_{\text{site}}$):**
   $$W_{\text{site}}(r, t) = E_{\text{IT}} \times \text{WUE}_{\text{site}}(r)$$

2. **Scope 2 — Indirect Off-Site Power Generation Water ($W_{\text{source}}$):**
   $$W_{\text{source}}(r, t) = E_{\text{total}} \times \text{EWIF}(r, t) = \left(E_{\text{IT}} \times \text{PUE}(r)\right) \times \text{EWIF}(r, t)$$

3. **Total Operational Water Footprint ($W_{\text{total}}$):**
   $$W_{\text{total}}(r, t) = W_{\text{site}}(r, t) + W_{\text{source}}(r, t) = E_{\text{IT}} \times \Big(\text{WUE}_{\text{site}}(r) + \big(\text{EWIF}(r, t) \times \text{PUE}(r)\big)\Big)$$

4. **Source-Inclusive Water Usage Effectiveness ($\text{WUE}_{\text{source}}$):**
   $$\text{WUE}_{\text{source}}(r, t) = \text{WUE}_{\text{site}}(r) + \big(\text{EWIF}(r, t) \times \text{PUE}(r)\big)$$

5. **Scarcity-Weighted Water Usage Impact ($\text{WUI}$, Optional):**
   $$\text{WUI}(r, t) = W_{\text{total}}(r, t) \times \big(\text{WSF}(r) + 1\big)$$

### 2.3 Water Savings Calculation ($\Delta W_{\text{total}}$)
When the scheduler shifts a workload spatially (from default region $r_0$ to optimal region $r^*$) and/or temporally (from arrival time $t_0$ to scheduled time $t^*$), compute savings against the unshifted baseline:

$$\Delta W_{\text{site}} = W_{\text{site, baseline}}(r_0, t_0) - W_{\text{site, actual}}(r^*, t^*)$$

$$\Delta W_{\text{source}} = W_{\text{source, baseline}}(r_0, t_0) - W_{\text{source, actual}}(r^*, t^*)$$

$$\Delta W_{\text{total}} = W_{\text{total, baseline}}(r_0, t_0) - W_{\text{total, actual}}(r^*, t^*)$$

*Note: If energy savings $\Delta E_{\text{IT}}$ were also achieved (e.g., via spot/ARM runner selection or build caching), use $E_{\text{IT, baseline}}$ for baseline water and $E_{\text{IT, actual}}$ for actual water.*

---

## 3. Data Sources & Ingestion Strategy

Integrate water parameters into the existing grid/region metadata service using a **3-tier resolution strategy**:

### Tier 1: Live Grid Water Intensity (`EWIF`) via Electricity Maps API
* **Endpoint:** `GET https://api.electricitymap.org/v3/water-intensity/latest?zone={ZONE}` (and `/forecast` for temporal scheduling).
* **Mapping:** Extract freshwater consumption intensity in $\text{L/kWh}$ (convert from $\text{m}^3/\text{MWh}$ if returned in those units: $1\text{ m}^3/\text{MWh} = 1.0\text{ L/kWh}$).
* **Caching:** Cache responses per grid zone using the exact same TTL as existing carbon intensity queries (e.g., 15–60 minutes) to avoid redundant API calls.

### Tier 2: Fuel-Mix Derivation Fallback (`EWIF`)
If the live `/water-intensity` endpoint is unavailable on the current API tier, derive $\text{EWIF}(r, t)$ from the existing grid power breakdown (`powerConsumptionBreakdown` in $\text{MW}$ or percentage share $s_k$ per fuel source $k$) using peer-reviewed median operational water consumption factors (Macknick et al., 2012):

$$\text{EWIF}(r, t) = \sum_{k} s_k(r, t) \times f_{\text{water}, k}$$

| Fuel / Generation Type ($k$) | Median Water Consumption $f_{\text{water}, k}$ ($\text{L/kWh}$) |
| :--- | :---: |
| `coal` | `1.85` |
| `gas` (Natural Gas Combined Cycle) | `0.78` |
| `nuclear` | `2.30` |
| `biomass` | `2.10` |
| `hydro` (Reservoir evaporation allocation) | `4.50` *(or `0.00` if excluding hydro evaporation per ISO 30134-9)* |
| `geothermal` | `1.40` |
| `solar` (PV) | `0.02` |
| `wind` | `0.004` |
| `unknown` / `other` | `1.10` |

> **Configuration Flag:** Add a boolean config `EXCLUDE_HYDRO_EVAPORATION` (default: `true` for operational thermoelectric parity, matching Google/Microsoft reporting conventions; set `false` for full watershed accounting).

### Tier 3: Static Cloud Region Coefficients (`PUE`, `WUE_site`, `EWIF_default`, `WSF`)
Create a versioned configuration file `config/region_water_coefficients.json` (or extend the existing region metadata table) using verified industry benchmarks (GSF Real Time Cloud, CCF, Li et al. 2023/2025, and cloud sustainability reports):

```json
{
  "regions": {
    "us-east-1": {
      "grid_zone": "US-MIDA-PJM",
      "pue": 1.135,
      "wue_site_l_per_kwh": 0.55,
      "ewif_default_l_per_kwh": 1.18,
      "wsf": 0.25,
      "cooling_type": "hybrid_evaporative"
    },
    "us-west-2": {
      "grid_zone": "US-NW-PACW",
      "pue": 1.135,
      "wue_site_l_per_kwh": 0.30,
      "ewif_default_l_per_kwh": 0.42,
      "wsf": 0.35,
      "cooling_type": "free_air_economizer"
    },
    "us-west-1": {
      "grid_zone": "US-CAL-CISO",
      "pue": 1.135,
      "wue_site_l_per_kwh": 0.85,
      "ewif_default_l_per_kwh": 0.68,
      "wsf": 0.85,
      "cooling_type": "evaporative_stressed"
    },
    "eu-north-1": {
      "grid_zone": "SE-SE3",
      "pue": 1.10,
      "wue_site_l_per_kwh": 0.05,
      "ewif_default_l_per_kwh": 0.08,
      "wsf": 0.05,
      "cooling_type": "free_air_nordic"
    },
    "eu-central-1": {
      "grid_zone": "DE",
      "pue": 1.135,
      "wue_site_l_per_kwh": 0.18,
      "ewif_default_l_per_kwh": 0.92,
      "wsf": 0.30,
      "cooling_type": "air_cooled_chiller"
    },
    "ap-south-1": {
      "grid_zone": "IN-WE",
      "pue": 1.25,
      "wue_site_l_per_kwh": 1.45,
      "ewif_default_l_per_kwh": 1.65,
      "wsf": 0.90,
      "cooling_type": "evaporative_tropical"
    }
  },
  "fallback_default": {
    "pue": 1.15,
    "wue_site_l_per_kwh": 0.50,
    "ewif_default_l_per_kwh": 1.10,
    "wsf": 0.30,
    "cooling_type": "default_mixed"
  }
}
```

---

## 4. Integration Touchpoints Across the Platform

Locate the corresponding modules in the existing codebase and apply these exact, non-breaking extensions:

### Touchpoint A: CI/CD Workload Scheduler (Decision Engine)
* **Existing Behavior:** Scores candidate `(region, time_slot)` pairs using grid carbon intensity and queue delay.
* **Extension:** Add an optional multi-objective sustainability score controlled by configurable weights (`WEIGHT_CARBON`, `WEIGHT_WATER`, `WEIGHT_DELAY`, defaulting `WEIGHT_WATER = 0.0` until enabled by team/org policy so existing scheduling behavior remains 100% deterministic by default):
  $$\text{NormalizedScore}(r, t) = w_c \cdot \frac{\text{CI}(r, t)}{\text{CI}_{\text{ref}}} + w_w \cdot \frac{\text{WUE}_{\text{source}}(r, t)}{\text{WUE}_{\text{ref}}} + w_d \cdot \frac{\Delta t_{\text{delay}}}{\Delta t_{\text{max}}}$$
  *(Recommended reference normalizers: $\text{CI}_{\text{ref}} = 400\text{ gCO}_2\text{eq/kWh}$, $\text{WUE}_{\text{ref}} = 2.0\text{ L/kWh}$.)*

### Touchpoint B: Telemetry & Pipeline Run Record Schema
Extend the pipeline execution record (database model / JSON event / API response) with an additive `water_metrics` object:

```json
{
  "pipeline_run_id": "run_98765",
  "team_id": "payments-core",
  "energy_it_kwh": 0.42,
  "energy_total_kwh": 0.4767,
  "carbon_metrics": {
    "...": "PRESERVE ALL EXISTING CARBON FIELDS UNCHANGED"
  },
  "water_metrics": {
    "wue_site_l_per_kwh": 0.05,
    "ewif_l_per_kwh": 0.08,
    "wue_source_l_per_kwh": 0.138,
    "water_site_liters": 0.021,
    "water_source_liters": 0.0381,
    "water_total_liters": 0.0591,
    "water_scarcity_impact_liters": 0.0621,
    "baseline_water_total_liters": 0.8925,
    "water_saved_liters": 0.8334,
    "water_savings_pct": 93.38,
    "data_source": "electricity_maps_live | fuel_mix_derived | static_fallback"
  }
}
```

### Touchpoint C: Team SLO & Budget Enforcement Engine
* **Existing Behavior:** Evaluates team carbon budget consumption against an SLO threshold (e.g., monthly $\text{kgCO}_2\text{e}$ budget with warn/block/defer policies).
* **Extension:** Add parallel support for an optional `water_budget_liters` field in the team SLO configuration:
  * If `water_budget_liters` is `null` or omitted, skip water SLO enforcement completely.
  * If configured, track cumulative `water_total_liters` per team/window and emit the exact same SLO status states (`OK`, `WARNING`, `BREACHED`) and actions (`alert`, `defer_to_low_water_window`, `block`) used by the carbon SLO engine.

### Touchpoint D: Observability, Prometheus Metrics & DORA Dashboard
Expose the following Prometheus gauges/counters alongside existing carbon and DORA metrics (`deployment_frequency`, `lead_time_for_changes`, `change_failure_rate`, `mttr`):

* `cicd_pipeline_water_consumption_liters_total` (Counter, labels: `team`, `repo`, `region`, `scope="site|source"`)
* `cicd_pipeline_water_saved_liters_total` (Counter, labels: `team`, `repo`, `baseline_region`, `target_region`)
* `cicd_region_wue_source_liters_per_kwh` (Gauge, labels: `region`)
* `cicd_team_water_budget_remaining_ratio` (Gauge, labels: `team`)

Update the UI/Dashboard component displaying DORA + Carbon metrics to render a **Water Footprint & Savings** summary card (Total Water Consumed in $\text{L}$, Water Saved vs. Baseline in $\text{L}$ and $\%$, and Scope 1 vs. Scope 2 breakdown).

---

## 5. Verification & Test Plan

The implementing AI agent must add unit and integration tests covering these 4 scenarios before completing the task:

1. **Formula Accuracy Test:** Given $E_{\text{IT}} = 1.0\text{ kWh}$, $\text{PUE} = 1.2$, $\text{WUE}_{\text{site}} = 0.5\text{ L/kWh}$, $\text{EWIF} = 1.5\text{ L/kWh}$, verify:
   * $W_{\text{site}} = 0.5\text{ L}$
   * $W_{\text{source}} = 1.8\text{ L}$
   * $W_{\text{total}} = 2.3\text{ L}$
2. **Spatial Shift Savings Test:** Simulate shifting a $2.0\text{ kWh}$ job from `ap-south-1` ($\text{PUE}=1.25, \text{WUE}_{\text{site}}=1.45, \text{EWIF}=1.65 \implies W_{\text{total}} = 7.025\text{ L}$) to `eu-north-1` ($\text{PUE}=1.10, \text{WUE}_{\text{site}}=0.05, \text{EWIF}=0.08 \implies W_{\text{total}} = 0.276\text{ L}$), asserting $\Delta W_{\text{total}} = 6.749\text{ L}$ ($96.07\%$ savings).
3. **Fallback & Resilience Test:** Simulate an HTTP 500 / timeout from Electricity Maps and an unknown cloud region ID; verify the pipeline completes without error using `fallback_default` values and sets `data_source = "static_fallback"`.
4. **Backward Compatibility Test:** Run all existing carbon calculation, DORA reporting, and CI/CD scheduling tests to confirm 100% pass rate with zero regressions.

---

## 6. Academic & Standards References (For Documentation/UI Tooltips)
* **The Green Grid (2011, 2025):** *White Paper #35 (WUE™)* & *White Paper #95 (WUI)* — Defines $\text{WUE}_{\text{site}}$, $\text{WUE}_{\text{source}} = (\text{EWIF} \times \text{PUE}) + \text{WUE}_{\text{site}}$, and scarcity-weighted $\text{WUI}$.
* **ISO/IEC 30134-9:2022:** *Data centres key performance indicators — Part 9: Water usage effectiveness (WUE)*.
* **Macknick et al. (2012):** *Operational water consumption and withdrawal factors for electricity generating technologies*, Environmental Research Letters, 7(4).
* **Li et al. (2023/2025):** *Making AI Less "Thirsty": Uncovering and Addressing the Secret Water Footprint of AI Models*, Communications of the ACM.