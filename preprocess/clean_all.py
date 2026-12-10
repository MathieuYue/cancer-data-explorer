"""
Clean all raw files into one CSV per table, matching schema.sql exactly

Input folder must contain:
    worldbank.csv                         
    World Bank (wide: one column per indicator)
    GBD exports
    studies.csv, 
    conditions.csv, 
    facilities.csv   

    python clean_all.py --in data --out clean

Output (import in this order; parents before children):
    Country, CancerType, RiskFactor, Indicator, ClinicalTrial,
    CancerStatistic, RiskExposure, CountryIndicator,
    TrialCondition, TrialSite, CancerRiskFactor, TrialCancer
"""
import argparse
import logging
import re
import sys
import warnings
from pathlib import Path

import country_converter as coco
import pandas as pd

logging.getLogger("country_converter").setLevel(logging.ERROR)
warnings.filterwarnings("ignore", message="This pattern is interpreted as a regular expression")
CC = coco.CountryConverter()

GBD_FILES = ["table1.csv", "table2.csv", "table3.csv"]

NAME_OVERRIDES = {}


UNIT_OVERRIDES = {
    "SH_UHC_SCI": "index (0-100)",
    "SP.POP.TOTL": "people",
    "AG.PRD.FOOD.XD": "index (2014-2016 = 100)",
    "SH.ALC.PCAP.LI": "liters of pure alcohol per capita (15+)",
}


CATEGORY_BY_PREFIX = [
    ("NY.", "Economy"), ("SH.XPD", "Health spending"), ("SH.MED", "Health workforce & capacity"),
    ("SH_UHC", "Health coverage"), ("SP.", "Demographics"),
    ("SH.PRV", "Risk factors"), ("SH.ALC", "Risk factors"), ("EN.ATM", "Risk factors"),
    ("EG.CFT", "Environment & WASH"), ("SH.H2O", "Environment & WASH"),
    ("SH.STA", "Environment & WASH"), ("AG.", "Food & agriculture"),
]


RISKS = {
    1: ("Smoking",       "Behavioral",    "SH.PRV.SMOK"),
    2: ("Alcohol use",   "Behavioral",    "SH.ALC.PCAP.LI"),
    3: ("Air pollution", "Environmental", "EN.ATM.PM25.MC.M3"),
}


RISK_CANCER_LINKS = {
    "Smoking": ["Tracheal, bronchus, and lung cancer", "Esophageal cancer", "Stomach cancer",
                "Colon and rectum cancer", "Liver cancer", "Pancreatic cancer", "Cervical cancer",
                "Ovarian cancer", "Bladder cancer", "Kidney cancer", "Leukemia"],
    "Alcohol use": ["Esophageal cancer", "Colon and rectum cancer", "Liver cancer", "Breast cancer"],
    "Air pollution": ["Tracheal, bronchus, and lung cancer"],
}

CANCER_PATTERN = (r"cancer|carcinoma|neoplas|tumou?r|leuka?emia|lymphoma|myeloma|"
                  r"glioma|glioblastoma|melanoma|sarcoma|blastoma|mesothelioma|malignan|"
                  r"metasta|oncolog|\b(nsclc|sclc|hcc|crc|aml|cll|cml|rcc|gist)\b")


TYPE_PATTERNS = {
    "Tracheal, bronchus, and lung cancer": (r"lung|bronch|trache", r"\b(nsclc|sclc)\b"),
    "Breast cancer": (r"breast", None),
    "Colon and rectum cancer": (r"colon|colorectal|rect(al|um)|bowel", r"\bcrc\b"),
    "Stomach cancer": (r"stomach|gastric", None),
    "Liver cancer": (r"liver|hepat", r"hepatocellular|hepatoma|\bhcc\b"),
    "Pancreatic cancer": (r"pancrea", None),
    "Prostate cancer": (r"prostat", None),
    "Cervical cancer": (r"cervi(x|cal)", None),
    "Ovarian cancer": (r"ovar|fallopian", None),
    "Kidney cancer": (r"kidney|renal", r"\brcc\b|nephroblastoma|wilms"),
    "Bladder cancer": (r"bladder|urothelial", None),
    "Thyroid cancer": (r"thyroid", None),
    "Esophageal cancer": (r"o?esophag", None),
    "Leukemia": (r"leuka?emia|\b(aml|cll|cml)\b", r"leuka?emia|\b(aml|cll|cml)\b"),
    "Brain and central nervous system cancer": (
        r"brain|cns|central nervous|spinal cord",
        r"glioma|glioblastoma|astrocytoma|medulloblastoma|ependymoma|oligodendroglioma"),
}



def die(msg):
    sys.exit(f"\nERROR: {msg}")


def note(msg):
    print(f"  note: {msg}")


def as_list(x):
    return x if isinstance(x, list) else [x]


def read(path, cols=None):
    """Read a comma- or pipe-delimited file as strings; fail clearly on missing columns."""
    path = Path(path)
    if not path.exists():
        die(f"file not found: {path}")
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        header = f.readline()
    sep = "|" if header.count("|") > header.count(",") else ","
    df = pd.read_csv(path, sep=sep, dtype=str, index_col=False, encoding="utf-8-sig",
                     low_memory=False,
                     usecols=(lambda c: c.strip() in cols) if cols else None)
    df.columns = [c.strip() for c in df.columns]
    if cols:
        missing = set(cols) - set(df.columns)
        if missing:
            die(f"{path.name} is missing columns {sorted(missing)}; has {list(df.columns)[:15]}")
        df = df[list(cols)]
    return df


def names_to_iso3(names):
    names = [n for n in pd.unique(pd.Series(names).dropna())]
    if not names:
        return {}
    found = as_list(CC.convert(names, to="ISO3"))
    return {n: NAME_OVERRIDES.get(n) or (i if i != "not found" else None) for n, i in zip(names, found)}


def truncate(s, n, label):
    long_ = s.str.len() > n
    if long_.any():
        note(f"{long_.sum():,} {label} values longer than {n} chars were truncated")
    return s.str.slice(0, n)


def to_int(s):
    return pd.to_numeric(s, errors="coerce").astype("Int64")


class Writer:

    def __init__(self, out):
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.tables = {}

    def write(self, df, table, columns, pk, not_null=(), max_len=None, unique=()):
        df = df[columns]                                 
        pk = as_list(pk)
        problems = []
        if df.duplicated(pk).any():
            problems.append(f"duplicate primary key {pk}, e.g. "
                            f"{df.loc[df.duplicated(pk, keep=False), pk].head(3).to_dict('records')}")
        for c in set(not_null) | set(pk):
            if df[c].isna().any():
                problems.append(f"{c} has {df[c].isna().sum():,} NULLs but is NOT NULL")
        for c in unique:
            if df[c].duplicated().any():
                problems.append(f"{c} must be UNIQUE: {df.loc[df[c].duplicated(), c].head(3).tolist()}")
        for c, n in (max_len or {}).items():
            if (df[c].dropna().astype(str).str.len() > n).any():
                problems.append(f"{c} has values longer than VARCHAR({n})")
        if problems:
            die(f"{table} fails schema checks:\n  - " + "\n  - ".join(problems))
        df.to_csv(self.out / f"{table}.csv", index=False)
        self.tables[table] = df
        print(f"✓ {table + '.csv':22s} {len(df):>10,} rows   {columns}")
        return df

    def check_fk(self, child, cols, parent, pcols):
        cols, pcols = as_list(cols), as_list(pcols)
        c = self.tables[child][cols].astype(str).drop_duplicates()
        p = set(map(tuple, self.tables[parent][pcols].astype(str).values))
        bad = [tuple(r) for r in c.values if tuple(r) not in p]
        status = "ok" if not bad else f"{len(bad)} MISSING, e.g. {bad[:3]}"
        print(f"  FK {child}({', '.join(cols)}) -> {parent}: {status}")
        return not bad



def load_world_bank(folder):
    wb = read(folder / "worldbank.csv")
    id_cols = ["Country Name", "Country Code", "Year"]
    if not set(id_cols) <= set(wb.columns):
        die(f"worldbank.csv needs columns {id_cols}")
    wb = wb[wb["Country Code"].notna() & (wb["Country Code"].str.strip().str.len() == 3)].copy()
    wb["Country Code"] = wb["Country Code"].str.strip()
    wb["Year"] = to_int(wb["Year"].str.extract(r"(\d{4})", expand=False))   # "2019 [YR2019]" ok

    codes = wb["Country Code"].unique().tolist()
    real = dict(zip(codes, [n != "not found" for n in
                            as_list(CC.convert(codes, src="ISO3", to="name_short"))]))
    aggregates = sorted(wb.loc[~wb["Country Code"].map(real), "Country Name"].unique())
    if aggregates:
        note(f"World Bank: dropped {len(aggregates)} aggregate rows (not countries): {aggregates}")
    wb = wb[wb["Country Code"].map(real)]

    headers = {}
    for col in wb.columns:
        if col in id_cols:
            continue
        name, sep, code = col.rpartition(" - ")
        if not sep:
            die(f"World Bank column without ' - CODE' suffix: {col!r}")
        headers[col] = (name.strip(), code.strip())
    long = wb.melt(id_vars=["Country Code", "Year"], value_vars=list(headers),
                   var_name="col", value_name="value")
    long["wb_code"] = long["col"].map(lambda c: headers[c][1])
    long["value"] = pd.to_numeric(long["value"].replace("..", None), errors="coerce")
    long = (long.dropna(subset=["value", "Year"])
                .rename(columns={"Country Code": "iso3_code", "Year": "year"})
                [["iso3_code", "wb_code", "year", "value"]])
    return headers, long


def load_gbd(folder):
    cols = ["measure_name", "location_id", "location_name", "sex_name", "age_name",
            "cause_id", "cause_name", "metric_name", "year", "val"]
    frames = []
    for f in GBD_FILES:
        df = read(folder / f, cols)
        print(f"  {f}: {len(df):,} rows")
        frames.append(df)
    gbd = pd.concat(frames, ignore_index=True)

    locs = gbd[["location_id", "location_name"]].drop_duplicates()
    by_id = as_list(CC.convert(to_int(locs["location_id"]).fillna(-1).astype(int).tolist(),
                               src="GBDcode", to="ISO3"))
    by_name = names_to_iso3(locs["location_name"])
    locs["iso3_code"] = [NAME_OVERRIDES.get(n) or (i if i != "not found" else by_name.get(n))
                         for n, i in zip(locs["location_name"], by_id)]
    dropped = sorted(locs.loc[locs["iso3_code"].isna(), "location_name"])
    if dropped:
        note(f"GBD: dropped locations that aren't single countries: {dropped}")
    gbd = gbd.merge(locs, on=["location_id", "location_name"]).dropna(subset=["iso3_code"])
    for c in ["measure_name", "sex_name", "age_name", "metric_name", "cause_name"]:
        gbd[c] = gbd[c].str.strip()
    gbd["cause_id"] = to_int(gbd["cause_id"])
    gbd["year"] = to_int(gbd["year"])
    gbd["val"] = pd.to_numeric(gbd["val"], errors="coerce")
    return gbd


def load_aact(folder):
    studies = read(folder / "studies.csv", ["nct_id", "start_date", "overall_status"])
    conds = read(folder / "conditions.csv", ["id", "nct_id", "name"])
    facs = read(folder / "facilities.csv", ["id", "nct_id", "city", "country"])
    for df in (studies, conds, facs):
        df["nct_id"] = df["nct_id"].str.strip()
    conds["name"] = conds["name"].str.strip()
    facs["country"] = facs["country"].str.strip()
    print(f"  studies: {len(studies):,}  conditions: {len(conds):,}  facilities: {len(facs):,}")
    return studies, conds, facs



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default=".", help="folder with the raw files")
    ap.add_argument("--out", default="clean")
    a = ap.parse_args()
    folder = Path(a.inp)
    W = Writer(a.out)

    print("Reading raw files ...")
    wb_headers, wb_long = load_world_bank(folder)
    gbd = load_gbd(folder)
    studies, conds, facs = load_aact(folder)


    fac_iso = names_to_iso3(facs["country"])
    unmapped = sorted(n for n, i in fac_iso.items() if i is None)
    if unmapped:
        note(f"AACT: country names not mapped (add to NAME_OVERRIDES if real): {unmapped}")
    facs["iso3_code"] = facs["country"].map(fac_iso)

    print("\nPARENT TABLES")


    sources = {"World Bank": set(wb_long["iso3_code"]), "GBD": set(gbd["iso3_code"]),
               "AACT": set(facs["iso3_code"].dropna())}
    isos = sorted(set().union(*sources.values()))
    country = pd.DataFrame({
        "iso3_code": isos,
        "country_name": as_list(CC.convert(isos, src="ISO3", to="name_short")),
        "region": as_list(CC.convert(isos, src="ISO3", to="UNregion")),
    }).replace("not found", None)
    W.write(country, "Country", ["iso3_code", "country_name", "region"], pk="iso3_code",
            not_null=["country_name"], max_len={"iso3_code": 3, "country_name": 100, "region": 100})
    print("    countries per source: " + ", ".join(f"{k} {len(v)}" for k, v in sources.items()))


    ct = (gbd[["cause_id", "cause_name"]].drop_duplicates()
          .rename(columns={"cause_id": "type_id", "cause_name": "cancer_name"})
          .sort_values("type_id"))
    W.write(ct, "CancerType", ["type_id", "cancer_name"], pk="type_id",
            not_null=["cancer_name"], unique=["cancer_name"], max_len={"cancer_name": 100})
    name_to_type = dict(zip(ct["cancer_name"], ct["type_id"]))


    wb_unit = {}
    for name, code in wb_headers.values():
        m = re.search(r"\(([^()]*)\)\s*$", name)
        wb_unit[code] = UNIT_OVERRIDES.get(code, m.group(1).strip() if m else None)
    rf = pd.DataFrame([(rid, n, cat, wb_unit.get(code)) for rid, (n, cat, code) in RISKS.items()],
                      columns=["risk_id", "risk_name", "category", "unit"])
    W.write(rf, "RiskFactor", ["risk_id", "risk_name", "category", "unit"], pk="risk_id",
            not_null=["risk_name"], unique=["risk_name"],
            max_len={"risk_name": 100, "category": 100, "unit": 50})

    ind_rows = []
    for name, code in wb_headers.values():
        cat = next((c for p, c in CATEGORY_BY_PREFIX if code.startswith(p)), None)
        if cat is None:
            note(f"no category rule for {code}; add one to CATEGORY_BY_PREFIX")
        ind_rows.append((code, name, wb_unit[code], cat))
    ind = pd.DataFrame(ind_rows, columns=["wb_code", "indicator_name", "unit", "category"])
    W.write(ind, "Indicator", ["wb_code", "indicator_name", "unit", "category"], pk="wb_code",
            not_null=["indicator_name"],
            max_len={"wb_code": 50, "indicator_name": 255, "unit": 100, "category": 100})

    is_cancer = conds["name"].str.contains(CANCER_PATTERN, case=False, na=False)
    cancer_ids = set(conds.loc[is_cancer, "nct_id"])
    st = studies[studies["nct_id"].isin(cancer_ids)].drop_duplicates("nct_id").copy()
    raw = st["start_date"].fillna("").str.strip().str.slice(0, 10)
    raw = raw.where(raw.str.len() != 7, raw + "-01")                # "2020-03" -> "2020-03-01"
    st["start_date"] = pd.to_datetime(raw, format="%Y-%m-%d", errors="coerce").dt.date
    bad_dates = raw.ne("") & st["start_date"].isna()
    if bad_dates.any():
        note(f"{bad_dates.sum():,} unparseable start_date values set to NULL")
    st["status"] = st["overall_status"].str.strip().str.upper()
    W.write(st, "ClinicalTrial", ["nct_id", "start_date", "status"], pk="nct_id",
            max_len={"nct_id": 20, "status": 100})
    trial_ids = set(st["nct_id"])
    print(f"    {len(cancer_ids):,} trials have a cancer condition; "
          f"{len(trial_ids):,} of them are in studies.csv")

    print("\nCHILD TABLES")

    cs = gbd.rename(columns={"cause_id": "type_id", "sex_name": "sex", "age_name": "age_group",
                             "measure_name": "measure", "metric_name": "metric", "val": "value"})
    key = ["iso3_code", "type_id", "year", "sex", "age_group", "measure", "metric"]
    dups = cs.duplicated(key).sum()
    if dups:
        note(f"dropped {dups:,} duplicate GBD rows (same key in more than one file)")
    cs = cs.drop_duplicates(key).sort_values(key).reset_index(drop=True)
    cs["stat_id"] = range(1, len(cs) + 1)
    W.write(cs, "CancerStatistic",
            ["stat_id", "iso3_code", "type_id", "year", "sex", "age_group", "measure", "metric", "value"],
            pk="stat_id", not_null=key,
            max_len={"sex": 20, "age_group": 50, "measure": 50, "metric": 50})


    code_to_risk = {code: rid for rid, (_, _, code) in RISKS.items()}
    missing = [c for c in code_to_risk if c not in set(wb_long["wb_code"])]
    if missing:
        note(f"risk exposure columns not found in worldbank.csv: {missing}")
    re_ = wb_long[wb_long["wb_code"].isin(code_to_risk)].copy()
    re_["risk_id"] = re_["wb_code"].map(code_to_risk)
    W.write(re_, "RiskExposure", ["iso3_code", "risk_id", "year", "value"],
            pk=["iso3_code", "risk_id", "year"])


    W.write(wb_long.drop_duplicates(["iso3_code", "wb_code", "year"]), "CountryIndicator",
            ["iso3_code", "wb_code", "year", "value"], pk=["iso3_code", "wb_code", "year"])


    tc = conds[conds["nct_id"].isin(trial_ids) & conds["name"].fillna("").ne("")].copy()
    tc["condition_id"] = to_int(tc["id"])
    tc["condition_name"] = truncate(tc["name"], 255, "condition_name")
    W.write(tc.dropna(subset=["condition_id"]), "TrialCondition",
            ["condition_id", "nct_id", "condition_name"], pk="condition_id",
            not_null=["nct_id", "condition_name"], max_len={"nct_id": 20, "condition_name": 255})

  
    ts = facs[facs["nct_id"].isin(trial_ids)].copy()
    no_c = ts["iso3_code"].isna().sum()
    if no_c:
        note(f"dropped {no_c:,} trial sites with blank/unmapped country (iso3_code is NOT NULL)")
    ts = ts.dropna(subset=["iso3_code"])
    ts["site_no"] = to_int(ts["id"])
    ts["city"] = truncate(ts["city"].str.strip(), 100, "city")
    W.write(ts.dropna(subset=["site_no"]).drop_duplicates(["nct_id", "site_no"]), "TrialSite",
            ["nct_id", "site_no", "iso3_code", "city"], pk=["nct_id", "site_no"],
            not_null=["iso3_code"], max_len={"nct_id": 20, "iso3_code": 3, "city": 100})


    risk_by_name = {n: rid for rid, (n, _, _) in RISKS.items()}
    crf_rows, unknown = [], set()
    for risk, cancers in RISK_CANCER_LINKS.items():
        for cname in cancers:
            if cname in name_to_type:
                crf_rows.append((name_to_type[cname], risk_by_name[risk]))
            else:
                unknown.add(cname)
    if unknown:
        note(f"RISK_CANCER_LINKS names not in CancerType (check spelling): {sorted(unknown)}")
    W.write(pd.DataFrame(crf_rows, columns=["type_id", "risk_id"]).drop_duplicates(),
            "CancerRiskFactor", ["type_id", "risk_id"], pk=["type_id", "risk_id"])


    no_pattern = sorted(set(name_to_type) - set(TYPE_PATTERNS))
    if no_pattern:
        note(f"no TYPE_PATTERNS entry for {no_pattern}; those types get no trials")
    c = conds[conds["nct_id"].isin(trial_ids)].dropna(subset=["name"])
    names = c["name"].str.lower()
    general = names.str.contains(CANCER_PATTERN, regex=True)
    links = []
    for cname, tid in name_to_type.items():
        if cname not in TYPE_PATTERNS:
            continue
        site, specific = TYPE_PATTERNS[cname]
        hit = names.str.contains(site, regex=True) & (
            general | (names.str.contains(specific, regex=True) if specific else False))
        links.append(pd.DataFrame({"nct_id": c.loc[hit, "nct_id"], "type_id": tid}))
    tcan = (pd.concat(links) if links else pd.DataFrame(columns=["nct_id", "type_id"]))
    tcan = tcan.drop_duplicates().sort_values(["type_id", "nct_id"])
    W.write(tcan, "TrialCancer", ["nct_id", "type_id"], pk=["nct_id", "type_id"])
    counts = tcan["type_id"].value_counts()
    print("    trials per cancer type: " + "; ".join(
        f"{n} {counts.get(t, 0):,}" for n, t in sorted(name_to_type.items(),
                                                        key=lambda kv: -counts.get(kv[1], 0))))

    print("\nFOREIGN KEY CHECKS")
    ok = all([
        W.check_fk("CancerStatistic", "iso3_code", "Country", "iso3_code"),
        W.check_fk("CancerStatistic", "type_id", "CancerType", "type_id"),
        W.check_fk("RiskExposure", "iso3_code", "Country", "iso3_code"),
        W.check_fk("RiskExposure", "risk_id", "RiskFactor", "risk_id"),
        W.check_fk("CountryIndicator", "iso3_code", "Country", "iso3_code"),
        W.check_fk("CountryIndicator", "wb_code", "Indicator", "wb_code"),
        W.check_fk("TrialCondition", "nct_id", "ClinicalTrial", "nct_id"),
        W.check_fk("TrialSite", "nct_id", "ClinicalTrial", "nct_id"),
        W.check_fk("TrialSite", "iso3_code", "Country", "iso3_code"),
        W.check_fk("CancerRiskFactor", "type_id", "CancerType", "type_id"),
        W.check_fk("CancerRiskFactor", "risk_id", "RiskFactor", "risk_id"),
        W.check_fk("TrialCancer", "nct_id", "ClinicalTrial", "nct_id"),
        W.check_fk("TrialCancer", "type_id", "CancerType", "type_id"),
    ])
    if not ok:
        die("foreign-key check failed (see above)")

    print("\nValues to use in queries:")
    for col in ["measure", "metric", "sex", "age_group"]:
        print(f"  {col:10s} {sorted(cs[col].unique())}")
    print(f"\nDone. {len(W.tables)} CSVs in {W.out}/")


if __name__ == "__main__":
    main()
