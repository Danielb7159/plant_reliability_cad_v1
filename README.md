# Industrial Plant Layout & Reliability Optimization (`plant_reliability_cad_v1`)

## Overview
CAD-first engineering and reliability workflow modeling a 140m x 90m industrial plant hall with 6 assets (`COMP-01`, `COMP-02`, `PUMP-01`, `CHIL-01`, `BOIL-01`, `PUMP-02`) across two production bays (`BAY-1`, `BAY-2`), coupling spatial clearance and aisle accessibility with preventive/corrective maintenance costs, downtime production loss, and Monte Carlo operational cost risk.

## Pipeline (`CAD -> Reliability Model -> Workbook & Audit`)
1. **Parametric CAD (`src/plant_cad_engine.py`):** Generates `output/plant_v1_layout.dxf` and `output/plant_v1_geometry.json`, checking pairwise safety clearance envelopes, maintenance aisle gap margins, and baseline expected downtime (`68.1 hr/yr`).
2. **Reliability & Cost Engine (`src/plant_reliability_engine.py`):** Computes PM, CM, downtime production loss, and spare-parts holding costs (in KES) with CAD-derived aisle accessibility multipliers, exporting `output/plant_reliability_v1.json` and `output/plant_v1_annotated.dxf`.
3. **Monte Carlo, Workbook & Audit (`src/build_and_audit_plant.py`):** Runs a 5,000-trial Monte Carlo simulation (`output/plant_reliability_mc_v1.json`), builds `output/Plant_Reliability_Model_v1.xlsx` with dynamic formulas and an embedded chart (`output/plant_v1_cost_dashboard.png`), and verifies deliverables (`FINAL STATUS: ALL CHECKS PASSED`).

## Key Baseline Metrics
* **Assets / Minimum Gap:** 6 assets / `18.0 m` (0 clearance overlaps, 0 aisle congestion flags)
* **Expected Downtime:** `68.1 hr/yr`
* **Base Annual Cost:** `4,215,570.00 KES` (PM: `863,785.70 KES` | CM: `924,000.00 KES` | Downtime Loss: `2,213,250.00 KES`)

## Output Deliverables
* `output/plant_v1_layout.dxf` & `output/plant_v1_annotated.dxf`
* `output/plant_v1_geometry.json`, `output/plant_reliability_v1.json` & `output/plant_reliability_mc_v1.json`
* `output/Plant_Reliability_Model_v1.xlsx` & `output/plant_v1_cost_dashboard.png`
