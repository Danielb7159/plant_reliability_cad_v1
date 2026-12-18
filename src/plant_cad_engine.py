import json
import math
from pathlib import Path
import ezdxf


def build_plant_cad(
    out_dxf: str = "output/plant_v1_layout.dxf",
    out_json: str = "output/plant_v1_geometry.json",
) -> dict:
    hall_w, hall_d = 140.0, 90.0
    min_aisle_target_m = 4.5

    asset_specs = [
        {"asset_id": "COMP-01", "name": "Air Compressor A", "zone": "BAY-1", "x0": 18.0, "y0": 18.0, "w": 12.0, "d": 10.0, "lambda_yr": 1.8, "mttr_hr": 6.5, "clr_m": 3.0},
        {"asset_id": "COMP-02", "name": "Air Compressor B", "zone": "BAY-1", "x0": 48.0, "y0": 18.0, "w": 12.0, "d": 10.0, "lambda_yr": 1.6, "mttr_hr": 6.0, "clr_m": 3.0},
        {"asset_id": "PUMP-01", "name": "Process Feed Pump 1", "zone": "BAY-1", "x0": 78.0, "y0": 18.0, "w": 10.0, "d": 9.0, "lambda_yr": 2.4, "mttr_hr": 4.5, "clr_m": 2.5},
        {"asset_id": "CHIL-01", "name": "Chiller Unit 1", "zone": "BAY-2", "x0": 20.0, "y0": 54.0, "w": 16.0, "d": 12.0, "lambda_yr": 1.2, "mttr_hr": 9.0, "clr_m": 3.5},
        {"asset_id": "BOIL-01", "name": "Steam Boiler 1", "zone": "BAY-2", "x0": 56.0, "y0": 54.0, "w": 16.0, "d": 12.0, "lambda_yr": 1.4, "mttr_hr": 10.5, "clr_m": 4.0},
        {"asset_id": "PUMP-02", "name": "Cooling Return Pump 2", "zone": "BAY-2", "x0": 90.0, "y0": 54.0, "w": 12.0, "d": 10.0, "lambda_yr": 2.1, "mttr_hr": 5.0, "clr_m": 2.5},
    ]

    aisle_y = 41.0
    pipe_y = 44.5
    pipe_len = round(112.0 - 14.0, 2)

    assets = []
    aisle_congestion_flags = []
    for a in asset_specs:
        x1 = round(a["x0"] + a["w"], 2)
        y1 = round(a["y0"] + a["d"], 2)
        cx = round(a["x0"] + a["w"] * 0.5, 2)
        cy = round(a["y0"] + a["d"] * 0.5, 2)
        area_m2 = round(a["w"] * a["d"], 2)

        if y1 <= aisle_y:
            aisle_gap_m = round(aisle_y - y1, 2)
        elif a["y0"] >= aisle_y:
            aisle_gap_m = round(a["y0"] - aisle_y, 2)
        else:
            aisle_gap_m = 0.0

        congested = aisle_gap_m < min_aisle_target_m
        if congested:
            aisle_congestion_flags.append({"asset_id": a["asset_id"], "aisle_gap_m": aisle_gap_m})

        clr = a["clr_m"]
        env = {
            "x0": round(a["x0"] - clr, 2),
            "y0": round(a["y0"] - clr, 2),
            "x1": round(x1 + clr, 2),
            "y1": round(y1 + clr, 2),
        }
        expected_downtime_hr = round(a["lambda_yr"] * a["mttr_hr"], 2)
        assets.append({
            **a,
            "x1": x1,
            "y1": y1,
            "cx": cx,
            "cy": cy,
            "area_m2": area_m2,
            "aisle_gap_m": aisle_gap_m,
            "aisle_congested": congested,
            "expected_downtime_hr_yr": expected_downtime_hr,
            "envelope": env,
        })

    overlaps = []
    min_asset_gap_m = None
    for i in range(len(assets)):
        for j in range(i + 1, len(assets)):
            u, v = assets[i], assets[j]
            eu, ev = u["envelope"], v["envelope"]
            dx = max(0.0, max(u["x0"] - v["x1"], v["x0"] - u["x1"]))
            dy = max(0.0, max(u["y0"] - v["y1"], v["y0"] - u["y1"]))
            gap = round(math.hypot(dx, dy) if (dx > 0 and dy > 0) else max(dx, dy), 2)
            if min_asset_gap_m is None or gap < min_asset_gap_m:
                min_asset_gap_m = gap
            if min(eu["x1"], ev["x1"]) > max(eu["x0"], ev["x0"]) and min(eu["y1"], ev["y1"]) > max(eu["y0"], ev["y0"]):
                overlaps.append({"pair": f"{u['asset_id']}-{v['asset_id']}", "gap_m": gap})

    doc = ezdxf.new("R2010")
    msp = doc.modelspace()

    layers = {
        "01_PLANT_BOUNDARY": 7,
        "02_EQUIPMENT_ASSETS": 3,
        "03_MAINTENANCE_AISLE": 8,
        "04_PROCESS_PIPING": 4,
        "05_SAFETY_CLEARANCE": 2,
        "06_ASSET_LABELS": 6,
    }
    for name, color in layers.items():
        lyr = doc.layers.add(name)
        lyr.color = color

    def add_rect(x0, y0, x1, y1, layer):
        msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": layer})

    add_rect(0.0, 0.0, hall_w, hall_d, "01_PLANT_BOUNDARY")
    add_rect(12.0, aisle_y - 2.5, 120.0, aisle_y + 2.5, "03_MAINTENANCE_AISLE")
    msp.add_line((14.0, pipe_y), (112.0, pipe_y), dxfattribs={"layer": "04_PROCESS_PIPING"})
    for a in assets:
        msp.add_line((a["cx"], a["cy"]), (a["cx"], pipe_y), dxfattribs={"layer": "04_PROCESS_PIPING"})

    for a in assets:
        add_rect(a["x0"], a["y0"], a["x1"], a["y1"], "02_EQUIPMENT_ASSETS")
        env = a["envelope"]
        add_rect(env["x0"], env["y0"], env["x1"], env["y1"], "05_SAFETY_CLEARANCE")
        lbl = msp.add_text(
            f"{a['asset_id']} (lam={a['lambda_yr']}/yr, MTTR={a['mttr_hr']}h)",
            height=1.3,
            dxfattribs={"layer": "06_ASSET_LABELS"},
        )
        lbl.set_placement((a["x0"], a["y1"] + 0.9))

    dxf_path = Path(out_dxf)
    dxf_path.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(dxf_path)

    payload = {
        "project": "plant_reliability_cad_v1",
        "dxf_file": str(dxf_path).replace("\\", "/"),
        "hall_dimensions_m": {"width": hall_w, "depth": hall_d},
        "asset_count": len(assets),
        "total_asset_area_m2": round(sum(a["area_m2"] for a in assets), 2),
        "min_asset_edge_gap_m": min_asset_gap_m,
        "clearance_overlap_count": len(overlaps),
        "clearance_overlaps": overlaps,
        "aisle_congestion_count": len(aisle_congestion_flags),
        "aisle_congestion_flags": aisle_congestion_flags,
        "process_header_length_m": pipe_len,
        "total_expected_downtime_hr_yr": round(sum(a["expected_downtime_hr_yr"] for a in assets), 2),
        "assets": assets,
    }

    json_path = Path(out_json)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = build_plant_cad()
    print(
        f"Plant CAD v1 built | Assets: {res['asset_count']} | Min Gap: {res['min_asset_edge_gap_m']}m | "
        f"Overlaps: {res['clearance_overlap_count']} | Aisle Flags: {res['aisle_congestion_count']} | "
        f"Expected Downtime: {res['total_expected_downtime_hr_yr']} hr/yr"
    )
