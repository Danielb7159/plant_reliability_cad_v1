import json
from pathlib import Path
import ezdxf


def run_plant_reliability(
    cad_json_path: str = "output/plant_v1_geometry.json",
    in_dxf_path: str = "output/plant_v1_layout.dxf",
    out_dxf_path: str = "output/plant_v1_annotated.dxf",
    out_json_path: str = "output/plant_reliability_v1.json",
) -> dict:
    cad = json.loads(Path(cad_json_path).read_text(encoding="utf-8"))
    assets = cad["assets"]

    # Cost parameters (KES)
    pm_annual_rate_kes = 145_000.0
    repair_cost_per_event_kes = 88_000.0
    downtime_loss_per_hr_kes = 32_500.0
    spare_holding_factor = 0.12

    asset_rows = []
    total_pm_kes = 0.0
    total_cm_kes = 0.0
    total_downtime_loss_kes = 0.0
    total_spare_kes = 0.0

    for a in assets:
        lam = float(a["lambda_yr"])
        mttr = float(a["mttr_hr"])
        dt_hr = float(a["expected_downtime_hr_yr"])

        # Accessibility factor: minor penalty if aisle gap < 6.0m
        aisle_gap = float(a["aisle_gap_m"])
        access_mult = 1.0 + max(0.0, (6.0 - aisle_gap) * 0.02)

        pm_cost = round(pm_annual_rate_kes * (a["area_m2"] / 140.0), 2)
        cm_cost = round(lam * repair_cost_per_event_kes * access_mult, 2)
        dt_cost = round(dt_hr * downtime_loss_per_hr_kes * access_mult, 2)
        spare_cost = round((pm_cost + cm_cost) * spare_holding_factor, 2)

        total_pm_kes += pm_cost
        total_cm_kes += cm_cost
        total_downtime_loss_kes += dt_cost
        total_spare_kes += spare_cost

        asset_rows.append({
            "asset_id": a["asset_id"],
            "name": a["name"],
            "zone": a["zone"],
            "lambda_yr": lam,
            "mttr_hr": mttr,
            "expected_downtime_hr_yr": dt_hr,
            "access_mult": round(access_mult, 4),
            "pm_cost_kes": pm_cost,
            "cm_cost_kes": cm_cost,
            "downtime_loss_kes": dt_cost,
            "spare_cost_kes": spare_cost,
            "annual_asset_cost_kes": round(pm_cost + cm_cost + dt_cost + spare_cost, 2),
        })

    total_pm_kes = round(total_pm_kes, 2)
    total_cm_kes = round(total_cm_kes, 2)
    total_downtime_loss_kes = round(total_downtime_loss_kes, 2)
    total_spare_kes = round(total_spare_kes, 2)
    total_annual_cost_kes = round(total_pm_kes + total_cm_kes + total_downtime_loss_kes + total_spare_kes, 2)

    doc = ezdxf.readfile(in_dxf_path)
    msp = doc.modelspace()
    if "07_RELIABILITY_TAGS" not in doc.layers:
        lyr = doc.layers.add("07_RELIABILITY_TAGS")
        lyr.color = 1

    for a, r in zip(assets, asset_rows):
        tag = msp.add_text(
            f"DT:{r['expected_downtime_hr_yr']:.1f}h/yr | Cost:{r['annual_asset_cost_kes']/1000:.0f}k KES",
            height=1.1,
            dxfattribs={"layer": "07_RELIABILITY_TAGS"},
        )
        tag.set_placement((a["x0"], a["y0"] - 1.6))

    out_dxf = Path(out_dxf_path)
    out_dxf.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(out_dxf)

    summary = {
        "project": cad["project"],
        "annotated_dxf": str(out_dxf).replace("\\", "/"),
        "total_expected_downtime_hr_yr": cad["total_expected_downtime_hr_yr"],
        "cost_summary_kes": {
            "pm_cost_kes": total_pm_kes,
            "cm_cost_kes": total_cm_kes,
            "downtime_loss_kes": total_downtime_loss_kes,
            "spare_cost_kes": total_spare_kes,
            "total_annual_cost_kes": total_annual_cost_kes,
        },
        "assets": asset_rows,
    }

    out_json = Path(out_json_path)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = run_plant_reliability()
    c = res["cost_summary_kes"]
    print(
        f"Plant Reliability v1 complete | Downtime: {res['total_expected_downtime_hr_yr']} hr/yr | "
        f"PM: {c['pm_cost_kes']:,.2f} KES | CM: {c['cm_cost_kes']:,.2f} KES | "
        f"Downtime Loss: {c['downtime_loss_kes']:,.2f} KES | Total Annual Cost: {c['total_annual_cost_kes']:,.2f} KES"
    )
