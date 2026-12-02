"""Independently reconstruct the saved analytic data using only Python stdlib.

Does not import preparation/training code, modify data, or assert that Census
administrative records are error-free. Source authenticity requires an external
comparison in addition to these internal reproduction checks.
"""
from pathlib import Path
from itertools import product
import csv
import hashlib
import io
import json
import math
import zipfile

ROOT=Path(__file__).resolve().parents[1]

def audit():
    raw=ROOT/"data/raw"
    manifest=json.loads((raw/"source.json").read_text())
    request=json.loads((raw/"extract_request.json").read_text())
    archive=raw/"qwi_extract.zip"
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    assert digest==manifest["sha256"],"Archive differs from recorded original hash"
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None,"Corrupt archive member"
        name=next(n for n in z.namelist() if n.endswith(".csv"))
        rows=list(csv.DictReader(io.StringIO(z.read(name).decode())))
        releases=z.read("version_qwi_combined.txt").decode().splitlines()
    years=[2019,2022,2024]
    industries={"5132","5182","5415"}
    ages={"A03","A05","A06"}
    assert len(rows)==6960
    keys=[(r["geography"],r["industry"],r["agegrp"],int(r["year"]),int(r["quarter"])) for r in rows]
    assert len(keys)==len(set(keys)),"Duplicate source keys"
    required={"periodicity":"Q","seasonadj":"U","geo_level":"S","ind_level":"4","ownercode":"A05",
              "sex":"0","race":"A0","ethnicity":"A0","education":"E0","firmage":"0","firmsize":"0"}
    for r in rows:
        assert all(r[k]==v for k,v in required.items()),"Unexpected source crossing"
        assert r["industry"] in industries and r["agegrp"] in ages|{"A00"}
        assert int(r["year"]) in years and int(r["quarter"]) in [1,2,3,4]
    processed=list(csv.DictReader((ROOT/"data/processed/states.csv").open()))
    saved={r["state_fips"]:r for r in processed}
    assert len(saved)==len(processed)==35
    included=[]
    numeric_checks=0
    max_error=0.0
    expected=set(product(industries,ages,years,[1,2,3,4]))
    for state in request["selected_areas"]["geo_ids"]:
        sr=[r for r in rows if r["geography"]==state]
        hr=[r for r in sr if r["agegrp"] in ages]
        base=[r for r in sr if r["agegrp"]=="A03" and r["year"]=="2022"]
        totals=[r for r in sr if r["agegrp"]=="A00" and r["year"]=="2022"]
        complete={(r["industry"],r["agegrp"],int(r["year"]),int(r["quarter"])) for r in hr}==expected
        eligible=complete and len(base)==12 and len(totals)==12
        for block,col in [(hr,"HirN"),(base,"EarnS"),(base,"EmpS"),(totals,"Emp")]:
            if any(r["s"+col] not in {"1","6"} for r in block):
                eligible=False
        if not eligible:
            assert state not in saved,"Excluded state appears in analytic sample"
            continue
        values={}
        for year in years:
            for group,label in [({"A03"},"young"),({"A05","A06"},"older")]:
                values[f"{label}_{year}"]=sum(float(r["HirN"]) for r in hr if int(r["year"])==year and r["agegrp"] in group)
        assert min(values.values())>0
        for label in ["young","older"]:
            ratio=values[f"{label}_2024"]/values[f"{label}_2022"]
            values[f"{label}_growth_pct"]=100*(ratio-1)
            values[f"{label}_growth_logpoints"]=100*math.log(ratio)
        values["hiring_growth_gap_logpoints"]=values["young_growth_logpoints"]-values["older_growth_logpoints"]
        values["pretrend_gap_logpoints"]=100*(math.log(values["young_2022"]/values["young_2019"])-math.log(values["older_2022"]/values["older_2019"]))
        values["tech_employment_2022"]=sum(float(r["Emp"]) for r in totals)/4
        values["young_monthly_earnings_2022"]=sum(float(r["EarnS"])*float(r["EmpS"]) for r in base)/sum(float(r["EmpS"]) for r in base)
        values["log_tech_employment_2022"]=math.log(values["tech_employment_2022"])
        values["log_young_earnings_2022"]=math.log(values["young_monthly_earnings_2022"])
        assert state in saved,"Eligible state absent from saved sample"
        for field,value in values.items():
            actual=float(saved[state][field])
            assert math.isfinite(value) and math.isclose(actual,value,rel_tol=1e-11,abs_tol=1e-9),(state,field,actual,value)
            numeric_checks+=1
            max_error=max(max_error,abs(actual-value))
        included.append(state)
    assert set(included)==set(saved)
    california=saved["06"]
    report={"scope":"Internal source-to-analysis reproduction, not independent source authentication or Census accuracy certification",
            "archive_integrity":"pass","matches_original_recorded_sha256":True,"source_records":len(rows),
            "duplicate_source_keys":0,"source_filters":"pass","release_metadata_lines":len(releases),
            "independently_reproduced_eligible_states":len(included),"excluded_requested_states":50-len(included),
            "numeric_field_comparisons":numeric_checks,"maximum_absolute_numeric_difference":max_error,
            "all_numeric_comparisons_passed":True,
            "california_spot_check":{k:float(california[k]) for k in ["young_2022","young_2024","older_2022","older_2024","hiring_growth_gap_logpoints"]},
            "external_reextraction_comparison":"not yet performed in this audit"}
    # Keep the internal check separate from any fresh-download comparison.
    output=ROOT/"results/data_audit_internal.json"
    output.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
    return report

if __name__=="__main__":
    audit()
