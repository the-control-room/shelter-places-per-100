# South Korea: civil-defence shelter totals (our own calculation)

`korea_shelters.py` sums the Ministry of the Interior and Safety (MOIS) nationwide list of civil-defence shelters (민방위대피시설) and writes `korea_shelters_by_sido.csv`.

## Raw file

- Dataset: 행정안전부_민방위대피시설, data.go.kr dataset 15044951 (https://www.data.go.kr/data/15044951/fileData.do). Provider MOIS; "공간범위 전국"; "해당 데이터는 매일 갱신되는 데이터로 2일전 기준으로 현행화 됩니다." Licence on the portal: "이용허락범위 제한 없음" (use permitted without restriction), free of charge.
- Download URL used: https://file.localdata.go.kr/file/download/civil_defense_shelter_info/info (the `/file/civil_defense_shelter_info/info` link printed on data.go.kr returns 403 from outside Korea; the `/file/download/` path served the file). No login or API key.
- Downloaded 2026-11-29 (UTC+3). File name served: `민방위대피시설.csv`; encoding CP949 although the header says UTF-8. 6,451,964 bytes, 18,861 rows, latest `최종수정시점` 2026-11-27 19:41:25.
- SHA-256: `0733f7309c901ec3f2350a708d4102e6eea0c5e6f1da427476e798231f346744`
- Archived copy: `../../kaynaklar/ham/kr-mois-minbangwi-daepisiseol-20261129.csv` (the raw file is not kept in this folder).

## Run

```
python -I korea_shelters.py ../../kaynaklar/ham/kr-mois-minbangwi-daepisiseol-20261129.csv
```

## What it counts

- Rows with `운영상태` = 사용중 (in use) only; 사용중지 (1,597) and 일시중지 (15) are left out.
- `최대수용인원` (stated maximum capacity, persons) and `시설면적(㎡)` are summed as given. In this file capacity equals floor area (1 person per m²) for 16,964 of 17,249 facilities in use; government-supported shelters use about 0.56 persons per m².
- Province comes from the first word of the road-name address (or lot address). The 2026 file uses the name 전남광주통합특별시 for both Gwangju and Jeonnam addresses; the script assigns Gwangju's five districts (동구, 서구, 남구, 북구, 광산구) to 광주 and the rest to 전남, so the rows line up with the 31 Dec 2025 population table.
- Population: MOIS 2026 Statistical Yearbook (행정안전통계연보), table 4-1-2-1, registered residents on 31 Dec 2025 (printed p. 105). National cross-check with World Bank SP.POP.TOTL 2025 (51,684,564).

## Result (run 2026-11-29)

- 17,249 facilities in use (17,157 underground); 17,001 public-use designated, 248 government-supported.
- Floor area 144,706,599 m²; stated capacity 144,680,934 persons.
- 283.0 places per 100 registered residents (51,117,378); 279.9 per 100 with the World Bank 2025 population.
- Seoul: 2,901 facilities, 30,039,644 places, 323.0 per 100 residents (9,299,548).

These are designated existing spaces (basements, underground car parks, subway stations), counted by floor area. They are not blast-rated purpose-built shelters, and the per-100 figure is not comparable with Swiss or Finnish shelter places.
