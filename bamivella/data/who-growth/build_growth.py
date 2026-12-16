"""Build who-growth/growth.json from WHO's anthro package tables (GPL-3, (c) WHO).

Reads untrusted data files only as text/zip-XML; nothing from them is executed.
Usage: python3 -I build_growth.py <who-growth dir>
"""
import csv
import json
import math
import re
import sys
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(sys.argv[1])
ANTHRO = ROOT / "raw-anthro"
WHO = ROOT / "raw-who"
CDC = ROOT / "raw-cdc"
DAYS_PER_MONTH = 30.4375  # WHO: 365.25 / 12
SEX = {"1": "boys", "2": "girls"}


def read_anthro(name):
    """{sex: {day: (L, M, S, loh)}} from a tab-separated anthro table."""
    out = {"boys": {}, "girls": {}}
    with open(ANTHRO / name, newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            out[SEX[row["sex"]]][int(row["age"])] = (
                float(row["l"]), float(row["m"]), float(row["s"]), row.get("loh"))
    return out


def interp(table, t):
    """Linear interpolation of the daily L, M, S at fractional day t (WHO's method
    for its monthly tables: month m = day m * 30.4375)."""
    d0 = int(math.floor(t))
    f = t - d0
    a = table[d0]
    if f == 0:
        return a[:3]
    b = table.get(d0 + 1)
    # past the last day (60 mo = day 1826.25), or crossing from lying length
    # (day 730) to standing height (731): extrapolate from the two days before
    if b is None or a[3] != b[3]:
        b, a = a, table[d0 - 1]  # extrapolate the length curve from days 729-730
        f = 1 + f
    return tuple(a[i] + f * (b[i] - a[i]) for i in range(3))


def monthly(table, measure, months):
    res = {}
    for sex in ("boys", "girls"):
        rows = []
        for m in months:
            L, M, S = interp(table[sex], m * DAYS_PER_MONTH)
            # one digit more than WHO's published monthly tables (4/4/5 decimals)
            row = {"m": m, "L": round(L, 5), "M": round(M, 5), "S": round(S, 6)}
            if measure == "length":
                row["kind"] = "length" if m <= 24 else "height"
            rows.append(row)
        res[sex] = rows
    return res


def read_xlsx(path):
    """Minimal xlsx reader (stdlib only): list of dict rows from sheet1."""
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        xml = z.read("xl/sharedStrings.xml").decode()
        shared = [re.sub(r"<[^>]+>", "", si) for si in re.findall(r"<si>(.*?)</si>", xml, re.S)]
    xml = z.read("xl/worksheets/sheet1.xml").decode()
    rows = []
    for r in re.findall(r"<row[^>]*>(.*?)</row>", xml, re.S):
        cells = []
        for attrs, body in re.findall(r"<c([^>]*?)(?:/>|>(.*?)</c>)", r, re.S):
            v = re.search(r"<v>(.*?)</v>", body or "")
            v = v.group(1) if v else ""
            if 't="s"' in attrs and v:
                v = shared[int(v)]
            cells.append(v)
        rows.append(cells)
    head = rows[0]
    return [dict(zip(head, r)) for r in rows[1:] if r and r[0] != ""]


def lms_value(L, M, S, z):
    return M * (1 + L * S * z) ** (1 / L) if L != 0 else M * math.exp(S * z)


def main():
    wei = read_anthro("weianthro.txt")
    len_ = read_anthro("lenanthro.txt")
    hc = read_anthro("hcanthro.txt")
    months = list(range(0, 61))
    data = {
        "weight": monthly(wei, "weight", months),
        "length": monthly(len_, "length", months),
        "head": monthly(hc, "head", months),
    }

    # --- verification against WHO's published monthly xlsx tables and CDC's CSVs
    problems, checked = [], 0
    TOL = {"L": 1.5e-4, "M": 1.5e-4, "S": 1.5e-5}  # <= 1.5 units in WHO's last published digit
    maxdiff = {"L": 0.0, "M": 0.0, "S": 0.0}
    xlsx = {
        ("weight", "boys"): ["wfa_boys_0_5.xlsx"], ("weight", "girls"): ["wfa_girls_0_5.xlsx"],
        ("length", "boys"): ["lhfa_boys_0_2.xlsx", "lhfa_boys_2_5.xlsx"],
        ("length", "girls"): ["lhfa_girls_0_2.xlsx", "lhfa_girls_2_5.xlsx"],
        ("head", "boys"): ["hcfa_boys_0_5.xlsx"], ("head", "girls"): ["hcfa_girls_0_5.xlsx"],
    }
    for (ind, sex), files in xlsx.items():
        ours = {r["m"]: r for r in data[ind][sex]}
        for fn in files:
            for row in read_xlsx(WHO / fn):
                m = int(float(row["Month"]))
                if fn.endswith("_2_5.xlsx") and m == 24:
                    continue  # 24 mo height row; our 24 mo row is lying length
                o = ours[m]
                for k in ("L", "M", "S"):
                    checked += 1
                    diff = abs(float(row[k]) - o[k])
                    maxdiff[k] = max(maxdiff[k], diff)
                    if diff > TOL[k]:
                        problems.append(f"WHO {fn} m={m} {k}: {row[k]} vs {o[k]}")
                # derived percentiles vs the published P3/P50/P97
                for p, z in (("P3", -1.880793608), ("P50", 0.0), ("P97", 1.880793608)):
                    checked += 1
                    v = lms_value(o["L"], o["M"], o["S"], z)
                    if abs(v - float(row[p])) > 0.0501:  # xlsx percentiles are 1-decimal
                        problems.append(f"WHO {fn} m={m} {p}: {row[p]} vs {v:.4f}")
    cdc = {
        ("weight", "boys"): "WHO-Boys-Weight-for-age-Percentiles.csv",
        ("weight", "girls"): "WHO-Girls-Weight-for-age-Percentiles.csv",
        ("length", "boys"): "WHO-Boys-Length-for-age-Percentiles.csv",
        ("length", "girls"): "WHO-Girls-Length-for-age-Percentiles.csv",
        ("head", "boys"): "WHO-Boys-Head-Circumference-for-age-Percentiles.csv",
        ("head", "girls"): "WHO-Girls-Head-Circumference-for-age-Percentiles.csv",
    }
    for (ind, sex), fn in cdc.items():
        ours = {r["m"]: r for r in data[ind][sex]}
        with open(CDC / fn, newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                if not (row.get("Month") or "").strip():
                    continue
                m = int(float(row["Month"]))
                for k in ("L", "M", "S"):
                    checked += 1
                    diff = abs(float(row[k]) - ours[m][k])
                    maxdiff[k] = max(maxdiff[k], diff)
                    if diff > TOL[k]:
                        problems.append(f"CDC {fn} m={m} {k}: {row[k]} vs {ours[m][k]}")
                o = ours[m]
                for col, z in (("5th", -1.644853627), ("25th", -0.67448975), ("50th", 0.0),
                               ("75th", 0.67448975), ("95th", 1.644853627)):
                    checked += 1
                    v = lms_value(o["L"], o["M"], o["S"], z)
                    if abs(v - float(row[col])) > 0.002:
                        problems.append(f"CDC {fn} m={m} {col}: {row[col]} vs {v:.6f}")

    commit = (ANTHRO / "COMMIT").read_text().strip()
    out = {
        "source": "WHO Child Growth Standards (2006), LMS parameters from WHO's R package "
                  "'anthro' (github.com/WorldHealthOrganization/anthro, data-raw/growthstandards, "
                  f"commit {commit}), linearly interpolated at day month x 30.4375 (WHO's method for its monthly tables)",
        "licence": "GPL-3.0 (copyright holder: World Health Organization)",
        "attribution": "Growth reference: WHO Child Growth Standards (World Health Organization, 2006). "
                       "Data: WHO 'anthro' package, (c) World Health Organization, GPL-3.0. "
                       "Not created or endorsed by WHO.",
        "url": "https://github.com/WorldHealthOrganization/anthro",
        "retrieved": date.today().isoformat(),
        "notes": "Months 0-60. length: 0-24 recumbent length (kind 'length'), 25-60 standing "
                 "height (kind 'height'); WHO's 24-month standing-height value is ~0.7 cm lower. "
                 "Percentile at z: M*(1+L*S*z)^(1/L). Verified against WHO's monthly xlsx tables "
                 "(L, M, S, P3, P50, P97) and CDC's WHO data files (L, M, S, 0-24 mo).",
        **data,
    }
    (ROOT / "growth.json").write_text(json.dumps(out, indent=1) + "\n")
    print("rows:", {k: {s: len(v[s]) for s in v} for k, v in data.items()})
    print("checked values:", checked, "mismatches:", len(problems), "max |diff| L/M/S:", maxdiff)
    for p in problems[:20]:
        print("  ", p)
    for ind, sex, m in (("weight", "boys", 0), ("weight", "boys", 6), ("weight", "boys", 12),
                        ("weight", "girls", 12), ("length", "boys", 12), ("length", "girls", 24),
                        ("length", "girls", 25), ("head", "boys", 0), ("head", "girls", 24)):
        r = data[ind][sex][m]
        print(f"{ind:6} {sex:5} m={m:2}  M={r['M']}  P3={lms_value(r['L'], r['M'], r['S'], -1.880793608):.2f}"
              f"  P97={lms_value(r['L'], r['M'], r['S'], 1.880793608):.2f}")


main()
