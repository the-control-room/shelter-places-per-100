"""Download the population snapshot used by places_per_100.py.

Source: World Bank, World Development Indicators, indicator SP.POP.TOTL
("Population, total"), licence CC BY 4.0.

The snapshot is committed to the repository (data/population_worldbank.csv)
so the calculation runs offline and always against the same numbers. Run this
script only to refresh the snapshot; it rewrites the CSV and the metadata file.

Standard library only.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

INDICATOR = "SP.POP.TOTL"
# ISO 3166-1 alpha-3 codes of every country that appears in data/shelter_places.csv
# or is named in the video as a country without a published figure.
COUNTRIES = [
    "CHE", "FIN", "SWE", "NOR", "DNK", "DEU", "POL", "ISR", "USA",
    "KOR", "JPN", "SGP", "GBR", "TUR", "EST", "LVA", "LTU",
]
URL = (
    "https://api.worldbank.org/v2/country/{codes}/indicator/{indicator}"
    "?format=json&per_page=20000"
)

DATA_DIR = Path(__file__).resolve().parent / "data"
CSV_PATH = DATA_DIR / "population_worldbank.csv"
META_PATH = DATA_DIR / "population_worldbank.meta.json"


def parse(payload: list) -> tuple[str, list[tuple[str, int, int]]]:
    """Turn the API's JSON into (last_updated, [(iso3, year, population), ...])."""
    header, rows = payload[0], payload[1]
    if header.get("pages", 1) != 1:
        raise ValueError("response is paginated; raise per_page")
    out = []
    for row in rows:
        if row["value"] is None:
            continue
        out.append((row["countryiso3code"], int(row["date"]), int(row["value"])))
    out.sort()
    return header.get("lastupdated", ""), out


def main() -> int:
    url = URL.format(codes=";".join(COUNTRIES), indicator=INDICATOR)
    request = urllib.request.Request(url, headers={"User-Agent": "places-per-100/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        raw = response.read()
    last_updated, rows = parse(json.loads(raw))

    missing = sorted(set(COUNTRIES) - {iso3 for iso3, _, _ in rows})
    if missing:
        print(f"no data returned for: {', '.join(missing)}", file=sys.stderr)
        return 1

    DATA_DIR.mkdir(exist_ok=True)
    with CSV_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["iso3", "year", "population"])
        writer.writerows(rows)

    meta = {
        "source": "World Bank, World Development Indicators",
        "indicator": INDICATOR,
        "licence": "CC BY 4.0",
        "url": url,
        "world_bank_last_updated": last_updated,
        "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rows": len(rows),
        "csv_sha256": hashlib.sha256(CSV_PATH.read_bytes()).hexdigest(),
    }
    META_PATH.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} rows to {CSV_PATH.name} (World Bank update {last_updated})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
