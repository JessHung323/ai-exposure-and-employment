"""Prepare the predefined tech-hiring comparison from the original Census ZIP.
No fitting or selection based on outcome significance occurs in this script.
"""
from pathlib import Path
import hashlib
import io
import json
import zipfile
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STATES = dict(s.split(":") for s in (
    "01:Alabama 02:Alaska 04:Arizona 05:Arkansas 06:California 08:Colorado 09:Connecticut 10:Delaware "
    "12:Florida 13:Georgia 15:Hawaii 16:Idaho 17:Illinois 18:Indiana 19:Iowa 20:Kansas 21:Kentucky "
    "22:Louisiana 23:Maine 24:Maryland 25:Massachusetts 26:Michigan 27:Minnesota 28:Mississippi "
    "29:Missouri 30:Montana 31:Nebraska 32:Nevada 33:New_Hampshire 34:New_Jersey 35:New_Mexico "
    "36:New_York 37:North_Carolina 38:North_Dakota 39:Ohio 40:Oklahoma 41:Oregon 42:Pennsylvania "
    "44:Rhode_Island 45:South_Carolina 46:South_Dakota 47:Tennessee 48:Texas 49:Utah 50:Vermont "
    "51:Virginia 53:Washington 54:West_Virginia 55:Wisconsin 56:Wyoming").split())
STATES = {k:v.replace("_", " ") for k,v in STATES.items()}
INDUSTRIES = ["5132", "5182", "5415"]
AGES = ["A03", "A05", "A06"]
YEARS = ["2019", "2022", "2024"]
GOOD_FLAGS = {"1", "6"}
INPUT_COLUMNS = ["state_fips", "log_tech_employment_2022", "log_young_earnings_2022", "pretrend_gap_logpoints", "hiring_growth_gap_logpoints"]

def load_source():
    path = ROOT / "data/raw/qwi_extract.zip"
    manifest_path = ROOT / "data/raw/source.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["sha256"]:
            raise ValueError("Source ZIP checksum does not match the saved manifest")
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.endswith(".csv")]
        if len(names) != 1:
            raise ValueError("Expected one CSV in original Census extract")
        d = pd.read_csv(io.BytesIO(z.read(names[0])), dtype=str, keep_default_na=False)
        metadata = z.read("version_qwi_combined.txt").decode()
    # All requested records must be the exact non-seasonally-adjusted private
    # state-industry-sex/age crossing. A00 is used only for baseline tech size.
    required = {"periodicity":"Q", "seasonadj":"U", "geo_level":"S", "ind_level":"4",
                "ownercode":"A05", "sex":"0", "race":"A0", "ethnicity":"A0", "education":"E0",
                "firmage":"0", "firmsize":"0"}
    for field, value in required.items():
        if not d[field].eq(value).all():
            raise ValueError(f"Unexpected source crossing: {field}")
    if not set(d.geography) <= set(STATES) or not set(d.industry) <= set(INDUSTRIES):
        raise ValueError("Unexpected source geography/industry")
    if not set(d.agegrp) <= set(AGES+["A00"]) or not set(d.year) <= set(YEARS):
        raise ValueError("Unexpected source age/year")
    key = ["geography","industry","agegrp","year","quarter"]
    if d.duplicated(key).any():
        raise ValueError("Duplicate source cells")
    return d, metadata

def state_record(d, state, measure="HirN"):
    """Return (record or None, reasons) with complete-cell checks BEFORE sums."""
    source = d[d.geography.eq(state)]
    h = source[source.agegrp.isin(AGES)].copy()
    base = source[(source.year=="2022") & (source.agegrp=="A03")].copy()
    total = source[(source.year=="2022") & (source.agegrp=="A00")].copy()
    reasons = []
    if len(h) != 108:
        reasons.append(f"missing required age/industry/year/quarter cells ({len(h)}/108)")
    if len(base) != 12 or len(total) != 12:
        reasons.append("incomplete baseline earnings or all-age employment cells")
    checks = [(h,measure), (base,"EarnS"), (base,"EmpS"), (total,"Emp")]
    for subset, column in checks:
        bad = ~subset["s"+column].isin(GOOD_FLAGS)
        if bad.any():
            reasons.append(f"{column}: {int(bad.sum())} suppressed/unreliable cells")
        if not bad.any():
            values = pd.to_numeric(subset[column], errors="coerce")
            if not np.isfinite(values).all() or (values < 0).any():
                reasons.append(f"{column}: invalid released numeric values")
    if reasons:
        return None, reasons
    for subset, cols in [(h,[measure]),(base,["EarnS","EmpS"]),(total,["Emp"])]:
        for column in cols:
            subset[column] = pd.to_numeric(subset[column], errors="raise")
    annual = h.groupby(["year","agegrp"])[measure].sum()
    hires = {}
    for year in YEARS:
        hires["young_"+year] = float(annual.loc[(year,"A03")])
        hires["older_"+year] = float(annual.loc[(year,"A05")]+annual.loc[(year,"A06")])
    if min(hires.values()) <= 0 or base.EmpS.sum() <= 0 or total.Emp.sum() <= 0:
        return None, ["nonpositive annual hiring/employment totals"]
    pay = float((base.EarnS*base.EmpS).sum()/base.EmpS.sum())
    if pay <= 0:
        return None, ["nonpositive baseline young-worker earnings"]
    young_log = 100*np.log(hires["young_2024"]/hires["young_2022"])
    older_log = 100*np.log(hires["older_2024"]/hires["older_2022"])
    pretrend = 100*(np.log(hires["young_2022"]/hires["young_2019"])-np.log(hires["older_2022"]/hires["older_2019"]))
    emp = float(total.Emp.sum()/4)
    return {"state_fips":state, "state":STATES[state], "measure":measure, **hires,
            "young_growth_pct":100*(hires["young_2024"]/hires["young_2022"]-1),
            "older_growth_pct":100*(hires["older_2024"]/hires["older_2022"]-1),
            "young_growth_logpoints":float(young_log), "older_growth_logpoints":float(older_log),
            "hiring_growth_gap_logpoints":float(young_log-older_log),
            "pretrend_gap_logpoints":float(pretrend), "tech_employment_2022":emp,
            "young_monthly_earnings_2022":pay, "log_tech_employment_2022":float(np.log(emp)),
            "log_young_earnings_2022":float(np.log(pay))}, []

def prepare():
    out = ROOT / "data/processed"
    out.mkdir(parents=True, exist_ok=True)
    source, metadata = load_source()
    records, audit = [], []
    for state in STATES:
        row, reasons = state_record(source, state)
        audit.append({"state_fips":state,"state":STATES[state],"included":row is not None,"reason":"; ".join(reasons) or "complete, valid source cells"})
        if row is not None:
            records.append(row)
    primary = pd.DataFrame(records).sort_values("state_fips").reset_index(drop=True)
    pd.DataFrame(audit).to_csv(out / "state_audit.csv", index=False)
    if not 30 <= len(primary) <= 50:
        raise ValueError(f"Design requires at least 30 eligible states; only {len(primary)} pass. See audit. Do not fit a smaller sample silently.")
    primary.to_csv(out / "states.csv", index=False)
    primary[INPUT_COLUMNS].to_csv(out / "model_input.csv", index=False, lineterminator="\n")
    # Keep the exact same states for the HirA sensitivity to isolate the measure.
    alternative = []
    for state in primary.state_fips:
        row, reasons = state_record(source, state, "HirA")
        if row is None:
            raise ValueError(f"All-hires sensitivity incomplete for eligible state {state}: {reasons}")
        alternative.append(row)
    all_hires = pd.DataFrame(alternative).sort_values("state_fips")
    all_hires.to_csv(out / "states_all_hires.csv", index=False)
    all_hires[INPUT_COLUMNS].to_csv(out / "model_input_all_hires.csv", index=False, lineterminator="\n")
    (out / "release_metadata.txt").write_text(metadata)
    summary = {"source_rows":len(source),"eligible_states":len(primary),"requested_states":50,
               "years":[2019,2022,2024],"industries":INDUSTRIES,"younger_age":"22–24","older_age":"35–54",
               "primary_measure":"HirN: new hires excluding recalls","accepted_status_flags":sorted(GOOD_FLAGS),
               "outcome_units":"young-minus-older hiring log-growth gap, in log points"}
    (out / "sample_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))
    return primary

if __name__ == "__main__":
    prepare()
