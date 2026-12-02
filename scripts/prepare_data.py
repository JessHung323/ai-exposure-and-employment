"""Download public inputs and build an audited, one-row-per-industry sample.

This is data preparation only. All model fitting and prediction happen in C.
Cached source snapshots are reused; pass --refresh to explicitly redownload.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import time
import urllib.request
from datetime import datetime, timezone
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "language_modeling.xlsx": "https://raw.githubusercontent.com/AIOE-Data/AIOE/main/Language%20Modeling%20AIOE%20and%20AIIE.xlsx",
    "qcew_2022.csv": "https://data.bls.gov/cew/data/api/2022/a/area/US000.csv",
    "qcew_2025.csv": "https://data.bls.gov/cew/data/api/2025/a/area/US000.csv",
    "naics_2022_to_2017.xlsx": "https://www.census.gov/naics/concordances/2022_to_2017_NAICS.xlsx",
    "naics_2017_to_2012.xlsx": "https://www.census.gov/naics/concordances/2017_to_2012_NAICS.xlsx",
}
HEADER = ["industry_code", "ai_exposure", "log_pay_2022", "log_employment_2022", "employment_change_pct"]

def download(url, path):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "STATS202A academic research; Python urllib"})
            with urllib.request.urlopen(req, timeout=60) as response:
                content = response.read()
            if path.suffix == ".xlsx" and not content.startswith(b"PK"):
                raise ValueError("Expected an Excel ZIP file, received another format")
            if path.suffix == ".csv" and not content.startswith(b'"area_fips"') and not content.startswith(b"area_fips"):
                raise ValueError("Expected a BLS CSV, possibly received an access-denied page")
            tmp = path.with_suffix(path.suffix + ".tmp")
            tmp.write_bytes(content)
            tmp.replace(path)
            return
        except Exception as exc:
            if attempt == 2:
                raise RuntimeError(f"Download failed: {url}\nDownload it in a browser and save it as {path}.\nExisting cached snapshots work offline.") from exc
            time.sleep(attempt + 1)

def code(value):
    s = str(value).strip()
    return s[:-2] if s.endswith(".0") else s

def concordance(path):
    # The first two columns describe the newer code, the next two the older.
    # Six-digit rows only; titles/notes must never become industry observations.
    raw = pd.read_excel(path, header=None, dtype=str)
    pairs = set()
    for newer, older in zip(raw.iloc[:, 0], raw.iloc[:, 2]):
        newer, older = code(newer), code(older)
        if re.fullmatch(r"\d{6}", newer) and re.fullmatch(r"\d{6}", older):
            pairs.add((older[:4], newer[:4]))
    if len(pairs) < 200:
        raise ValueError(f"Unexpected concordance format: {path}")
    old_to_new, new_to_old = {}, {}
    for older, newer in pairs:
        old_to_new.setdefault(older, set()).add(newer)
        new_to_old.setdefault(newer, set()).add(older)
    # Whole four-digit groups must correspond in both directions; no averages
    # of exposure scores, arbitrary splits, or many-to-one merges are allowed.
    return {old: next(iter(news)) for old, news in old_to_new.items()
            if len(news) == 1 and len(new_to_old[next(iter(news))]) == 1}

def read_qcew(path, year):
    d = pd.read_csv(path, dtype=str, keep_default_na=False)
    needed = {"area_fips", "own_code", "industry_code", "year", "qtr", "size_code", "disclosure_code", "annual_avg_emplvl", "avg_annual_pay"}
    if not needed.issubset(d.columns):
        raise ValueError(f"Unexpected QCEW schema: {path}")
    d = d[(d.area_fips == "US000") & (d.own_code == "5") & (d.size_code == "0") &
          (d.year == str(year)) & (d.qtr.str.upper() == "A") & d.industry_code.str.fullmatch(r"\d{4}")].copy()
    if d.industry_code.duplicated().any():
        raise ValueError("Duplicate private national four-digit industry rows")
    d["disclosed"] = d.disclosure_code.str.strip().eq("")
    for c in ["annual_avg_emplvl", "avg_annual_pay"]:
        d[c] = pd.to_numeric(d[c], errors="raise")
    return d.set_index("industry_code")

def prepare(refresh=False):
    raw_dir, out_dir = ROOT / "data/raw", ROOT / "data/processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = raw_dir / "sources.json"
    prior = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    manifest = {}
    for name, url in SOURCES.items():
        path = raw_dir / name
        fetched = refresh or not path.exists()
        if fetched:
            print(f"Downloading {name}")
            download(url, path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        previous = prior.get(name, {})
        if not fetched and previous.get("sha256") and digest != previous["sha256"]:
            raise ValueError(f"Cached source checksum changed: {path}; restore it or use --refresh")
        manifest[name] = {"url": url, "sha256": digest, "bytes": path.stat().st_size,
                          "retrieved_utc": datetime.now(timezone.utc).isoformat() if fetched else previous.get("retrieved_utc", "initial local source snapshot")}
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    ai = pd.read_excel(raw_dir / "language_modeling.xlsx", sheet_name="LM AIIE", dtype={"NAICS": str})
    if list(ai.columns) != ["NAICS", "NAICS Description", "Language Modeling AIIE"]:
        raise ValueError("Unexpected AI source schema")
    stable_12_17 = concordance(raw_dir / "naics_2017_to_2012.xlsx")
    map_17_22 = concordance(raw_dir / "naics_2022_to_2017.xlsx")
    q22, q25 = read_qcew(raw_dir / "qcew_2022.csv", 2022), read_qcew(raw_dir / "qcew_2025.csv", 2025)
    records, audit = [], []
    for _, a in ai.iterrows():
        original = code(a["NAICS"])
        item = {"source_code": original, "industry_name": a["NAICS Description"], "industry_code": "", "status": "excluded", "reason": ""}
        def exclude(reason):
            item["reason"] = reason
            audit.append(item.copy())
        if not re.fullmatch(r"\d{4}00", original):
            exclude("custom composite exposure group"); continue
        old = original[:4]
        # Original scores use OEWS industry groups. As a conservative safeguard
        # against an uncertain source-code vintage, require identical groups
        # across 2012/2017, then allow a bijective relabeling into NAICS 2022.
        if stable_12_17.get(old) != old:
            exclude("not an unchanged bijective four-digit group in 2012/2017"); continue
        if old not in map_17_22:
            exclude("ambiguous four-digit mapping from 2017 to 2022"); continue
        target = map_17_22[old]
        item["industry_code"] = target
        if target not in q22.index or target not in q25.index:
            exclude("missing national private employment in 2022 or 2025"); continue
        b, e = q22.loc[target], q25.loc[target]
        if not b.disclosed or not e.disclosed:
            exclude("suppressed QCEW source cell"); continue
        emp22, emp25, pay22 = float(b.annual_avg_emplvl), float(e.annual_avg_emplvl), float(b.avg_annual_pay)
        score = float(a["Language Modeling AIIE"])
        if not np.isfinite([emp22, emp25, pay22, score]).all() or min(emp22, emp25, pay22) <= 0:
            exclude("nonpositive or nonfinite employment/pay/exposure"); continue
        records.append({"industry_code": target, "source_code": original, "industry_name": a["NAICS Description"],
                        "ai_exposure": score, "employment_2022": emp22, "employment_2025": emp25,
                        "pay_2022": pay22, "log_pay_2022": np.log(pay22), "log_employment_2022": np.log(emp22),
                        "employment_change_pct": 100 * (emp25 / emp22 - 1)})
        item.update(status="included", reason="bijective mapping; positive disclosed data")
        audit.append(item)
    d = pd.DataFrame(records).sort_values("industry_code").reset_index(drop=True)
    if d.industry_code.duplicated().any() or not 30 <= len(d) <= 5000:
        raise ValueError("Sample must have 30–5000 unique industries")
    d.to_csv(out_dir / "industries.csv", index=False)
    d[HEADER].to_csv(out_dir / "model_input.csv", index=False, lineterminator="\n")
    pd.DataFrame(audit).to_csv(out_dir / "sample_audit.csv", index=False)
    summary = {"source_exposure_rows": len(ai), "included_industries": len(d),
               "excluded_by_reason": pd.DataFrame(audit).query("status == 'excluded'").reason.value_counts().to_dict(),
               "outcome": "100 * (annual average private employment 2025 / annual average private employment 2022 - 1)",
               "ownership": "private only (own_code=5)", "weighting": "equal weight per industry",
               "industry_classification": "QCEW NAICS 2022 for both years; conservative bijective exposure mapping"}
    (out_dir / "sample_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return d

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    prepare(args.refresh)
