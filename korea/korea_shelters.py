"""South Korea civil-defence shelters: national and per-province totals.

Input : the MOIS nationwide file "민방위대피시설.csv" (CP949), downloaded from
        https://file.localdata.go.kr/file/download/civil_defense_shelter_info/info
        (listed on data.go.kr as dataset 15044951, licence "이용허락범위 제한 없음").
Output: korea_shelters_by_sido.csv next to this script, and a summary on stdout.

Standard library only. Run:  python -I korea_shelters.py <path-to-csv>
"""
import csv
import hashlib
import io
import os
import sys
from collections import defaultdict

# Registered resident population, 31 Dec 2025: MOIS 2026 Statistical Yearbook
# (행정안전통계연보), table 4-1-2-1, printed p. 105 (PDF p. 151).
RESIDENTS_2025 = {
    "서울": 9299548, "부산": 3241600, "대구": 2353032, "인천": 3051961,
    "광주": 1392013, "대전": 1440729, "울산": 1091948, "세종": 391965,
    "경기": 13730135, "강원": 1508500, "충북": 1596502, "충남": 2136753,
    "전북": 1724856, "전남": 1779135, "경북": 2506526, "경남": 3207383,
    "제주": 664792,
}
RESIDENTS_2025_TOTAL = 51117378
WB_KOR_2025 = 51684564  # World Bank SP.POP.TOTL, KOR, 2025 (CC BY 4.0)

# First word of the address -> short province name used above.
SIDO_PREFIX = [
    ("서울", "서울"), ("부산", "부산"), ("대구", "대구"), ("인천", "인천"),
    ("광주", "광주"), ("대전", "대전"), ("울산", "울산"), ("세종", "세종"),
    ("경기", "경기"), ("강원", "강원"), ("충청북", "충북"), ("충청남", "충남"),
    ("전북", "전북"), ("전라북", "전북"), ("전라남", "전남"), ("전남", "전남"),
    ("경상북", "경북"), ("경상남", "경남"), ("제주", "제주"),
]


def sido_of(row):
    for field in ("도로명전체주소", "소재지전체주소"):
        addr = (row.get(field) or "").strip()
        if not addr:
            continue
        parts = addr.split()
        first = parts[0]
        # In the 2026 file Gwangju and Jeonnam addresses share the new name
        # "전남광주통합특별시"; split them back by district so they match the
        # 31 Dec 2025 population table (Gwangju = its five autonomous districts).
        if first.startswith("전남광주"):
            second = parts[1] if len(parts) > 1 else ""
            return "광주" if second in ("동구", "서구", "남구", "북구", "광산구") else "전남"
        for prefix, short in SIDO_PREFIX:
            if first.startswith(prefix):
                return short
    return "unknown"


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def main(path):
    sys.stdout.reconfigure(encoding="utf-8")
    raw = open(path, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    rows = list(csv.DictReader(io.StringIO(raw.decode("cp949"))))

    agg = defaultdict(lambda: defaultdict(float))
    status = defaultdict(int)
    latest = ""
    for r in rows:
        status[r["운영상태"]] += 1
        latest = max(latest, r.get("최종수정시점") or "")
        if r["운영상태"] != "사용중":  # in operation only
            continue
        s = sido_of(r)
        a = num(r["시설면적(㎡)"]) or 0.0
        c = num(r["최대수용인원"]) or 0.0
        kind = "gov" if r["시설구분"] == "정부지원시설" else "public"
        for key in (s, "TOTAL"):
            g = agg[key]
            g["facilities"] += 1
            g["area_m2"] += a
            g["capacity"] += c
            g[kind + "_facilities"] += 1
            g[kind + "_capacity"] += c
            if r["시설위치(지상/지하)"] == "지하":
                g["underground_facilities"] += 1

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "korea_shelters_by_sido.csv")
    order = list(RESIDENTS_2025) + ["unknown", "TOTAL"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sido", "facilities_in_operation", "underground",
                    "public_use_facilities", "gov_supported_facilities",
                    "area_m2", "stated_capacity_persons",
                    "residents_2025_12_31", "capacity_per_100_residents",
                    "area_m2_per_resident"])
        for k in order:
            if k not in agg:
                continue
            g = agg[k]
            pop = RESIDENTS_2025_TOTAL if k == "TOTAL" else RESIDENTS_2025.get(k)
            w.writerow([k, int(g["facilities"]), int(g["underground_facilities"]),
                        int(g["public_facilities"]), int(g["gov_facilities"]),
                        round(g["area_m2"], 2), int(g["capacity"]), pop or "",
                        round(100 * g["capacity"] / pop, 1) if pop else "",
                        round(g["area_m2"] / pop, 3) if pop else ""])

    t = agg["TOTAL"]
    print("file sha256       :", sha)
    print("rows              :", len(rows), dict(status))
    print("latest 최종수정시점:", latest)
    print("in operation      :", int(t["facilities"]),
          "(underground", int(t["underground_facilities"]), ")")
    print("public / gov      :", int(t["public_facilities"]), "/", int(t["gov_facilities"]))
    print("area m2           : %.0f" % t["area_m2"])
    print("capacity persons  : %d  (public %d, gov %d)" % (
        t["capacity"], t["public_capacity"], t["gov_capacity"]))
    print("per 100 residents (MOIS 2025-12-31 %d): %.1f" % (
        RESIDENTS_2025_TOTAL, 100 * t["capacity"] / RESIDENTS_2025_TOTAL))
    print("per 100 people    (World Bank 2025 %d): %.1f" % (
        WB_KOR_2025, 100 * t["capacity"] / WB_KOR_2025))
    s = agg["서울"]
    print("Seoul             : %d facilities, %d persons, %.1f per 100 residents" % (
        s["facilities"], s["capacity"], 100 * s["capacity"] / RESIDENTS_2025["서울"]))
    print("unknown province  :", int(agg["unknown"]["facilities"]) if "unknown" in agg else 0)
    print("wrote", out)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -I korea_shelters.py <민방위대피시설.csv>")
    main(sys.argv[1])
